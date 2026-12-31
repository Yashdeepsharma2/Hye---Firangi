"""Real aiosmtplib over a local scripted STARTTLS server, not Brevo or inbox delivery."""
import asyncio
import gc
import ssl
import subprocess
from datetime import datetime, timedelta, timezone

import pytest

import app.services.brevo_smtp as smtp


class AllowTestBudget:
    async def acquire(self):
        return True


@pytest.fixture
def tls_files(tmp_path):
    key, cert = tmp_path / 'key.pem', tmp_path / 'cert.pem'
    subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes',
                    '-keyout', str(key), '-out', str(cert), '-days', '1',
                    '-subj', '/CN=localhost', '-addext', 'subjectAltName=DNS:localhost'],
                   check=True, capture_output=True)
    return key, cert


@pytest.mark.parametrize('outcomes,expected,attempts', [
    (['accept'], 'accepted', 1),
    (['transient', 'accept'], 'accepted', 2),
    (['transient', 'transient'], 'failed', 2),
    (['permanent'], 'failed', 1),
    (['disconnect'], 'unknown', 1),
])
def test_scripted_starttls_data_results_and_queue_retry(monkeypatch, tls_files, outcomes, expected, attempts):
    key, cert = tls_files
    monkeypatch.setenv('SSL_CERT_FILE', str(cert))
    async def scenario():
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert, key)
        # aiosmtplib 4.0.1 can leave an internal disconnected future after a
        # lost DATA response. Capture only that known warning, not other errors.
        loop = asyncio.get_running_loop()
        previous_handler = loop.get_exception_handler()
        internal_disconnects = []
        unexpected_errors = []
        def handler(loop, details):
            from aiosmtplib.errors import SMTPServerDisconnected
            if (details.get('message') == 'Future exception was never retrieved'
                    and isinstance(details.get('exception'), SMTPServerDisconnected)):
                internal_disconnects.append(details['exception'])
            else:
                unexpected_errors.append(details)
        loop.set_exception_handler(handler)
        transcripts = []
        async def handle(reader, writer):
            data = []
            transcripts.append(data)
            async def send(line):
                writer.write((line + '\r\n').encode('ascii'))
                await writer.drain()
            try:
                await send('220 localhost ESMTP')
                while line := await reader.readline():
                    cmd = line.decode('ascii', errors='replace').strip()
                    data.append(cmd)
                    op = cmd.split(' ', 1)[0].upper()
                    if op == 'EHLO':
                        if writer.get_extra_info('ssl_object'):
                            await send('250-localhost\r\n250 AUTH PLAIN LOGIN')
                        else:
                            await send('250-localhost\r\n250 STARTTLS')
                    elif op == 'STARTTLS':
                        await send('220 Ready')
                        await writer.start_tls(context)
                    elif op == 'AUTH':
                        # Synthetic credentials only. No live provider contacted.
                        assert 'PLAIN' in cmd
                        await send('235 Authenticated')
                    elif op in ('MAIL', 'RCPT'):
                        await send('250 OK')
                    elif op == 'DATA':
                        await send('354 End with dot')
                        while (line := await reader.readline()) != b'.\r\n':
                            if not line:
                                return
                        result = outcomes[len(transcripts) - 1]
                        if result == 'disconnect':
                            return  # DATA received, response lost: acceptance is unknown.
                        await send({'accept': '250 queued', 'transient': '451 try later',
                                    'permanent': '550 rejected'}[result])
                    elif op == 'QUIT':
                        await send('221 bye')
                        return
                    else:
                        await send('500 unsupported')
            finally:
                writer.close()
                try:
                    await writer.wait_closed()
                except (OSError, ssl.SSLError):
                    pass
        server = await asyncio.start_server(handle, '127.0.0.1', 0)
        port = server.sockets[0].getsockname()[1]
        monkeypatch.setattr(smtp, 'BREVO_HOST', 'localhost')
        monkeypatch.setattr(smtp, 'BREVO_PORT', port)
        try:
            mailer = smtp.BrevoMailer(username='synthetic', password='synthetic', sender='sender@example.com', budget=AllowTestBudget(),
                                      hostname='localhost', port=port, timeout_seconds=3)
            queue = smtp.EmailDeliveryQueue(mailer, max_attempts=2, retry_delay_seconds=0)
            queue.start()
            result = await asyncio.wait_for(queue.submit(recipient='recipient@example.com', template='signup_otp',
                values={'name': 'Synthetic', 'otp': '012345', 'expires_minutes': 10},
                expires_at=datetime.now(timezone.utc) + timedelta(seconds=30)), 10)
            await queue.close()
            assert (result.status, result.attempts) == (expected, attempts)
            assert len(transcripts) == attempts
            for transcript in transcripts:
                assert sum(command == 'DATA' for command in transcript) == 1
                assert transcript.index('STARTTLS') < next(i for i, command in enumerate(transcript) if command.startswith('AUTH'))
        finally:
            server.close()
            await server.wait_closed()
            gc.collect()
            await asyncio.sleep(0)
            loop.set_exception_handler(previous_handler)
        assert not unexpected_errors
        assert not internal_disconnects or outcomes == ['disconnect']
    asyncio.run(scenario())


@pytest.mark.parametrize('mode', ['untrusted_certificate', 'no_starttls'])
def test_starttls_failure_never_downgrades_or_submits_message(monkeypatch, tls_files, mode):
    key, cert = tls_files
    async def scenario():
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert, key)
        commands = []
        async def handle(reader, writer):
            try:
                writer.write(b'220 localhost ESMTP\r\n'); await writer.drain()
                while line := await reader.readline():
                    command = line.decode('ascii', errors='replace').strip()
                    commands.append(command)
                    if command.startswith('EHLO'):
                        reply = b'250-localhost\r\n250 STARTTLS\r\n' if mode == 'untrusted_certificate' else b'250 localhost\r\n'
                        writer.write(reply); await writer.drain()
                    elif command == 'STARTTLS':
                        writer.write(b'220 Ready\r\n'); await writer.drain()
                        try:
                            await writer.start_tls(context)
                        except (OSError, ssl.SSLError, ConnectionError):
                            return
                    elif command == 'QUIT':
                        writer.write(b'221 bye\r\n'); await writer.drain()
                        return
                    else:
                        writer.write(b'500 rejected\r\n'); await writer.drain()
            finally:
                writer.close()
                try: await writer.wait_closed()
                except (OSError, ssl.SSLError): pass
        server = await asyncio.start_server(handle, '127.0.0.1', 0)
        port = server.sockets[0].getsockname()[1]
        monkeypatch.setattr(smtp, 'BREVO_HOST', 'localhost')
        monkeypatch.setattr(smtp, 'BREVO_PORT', port)
        # Point trust at an empty bundle, not at the generated server certificate.
        monkeypatch.setenv('SSL_CERT_FILE', str(cert.parent / 'missing.pem'))
        try:
            mailer = smtp.BrevoMailer(username='synthetic', password='synthetic', sender='sender@example.com', budget=AllowTestBudget(),
                                      hostname='localhost', port=port, timeout_seconds=3)
            message = smtp.render_message(sender=mailer.sender, recipient='recipient@example.com',
                template='signup_otp', values={'name': 'Synthetic', 'otp': '012345', 'expires_minutes': 10})
            status = await asyncio.wait_for(mailer.send_once(message, 'recipient@example.com', 3), 5)
            assert status != 'accepted'
            assert not any(command.startswith(('AUTH', 'MAIL', 'RCPT', 'DATA')) for command in commands)
            assert ('STARTTLS' in commands) == (mode == 'untrusted_certificate')
        finally:
            server.close(); await server.wait_closed()
    asyncio.run(scenario())
