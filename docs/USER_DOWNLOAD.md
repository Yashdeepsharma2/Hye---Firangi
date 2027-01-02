# User-controlled download

The experimental local tools screen offers an Android 10+ DownloadManager
handoff. The user enters an HTTPS URL without query, fragment or userinfo and a
simple filename, then sees the complete URL, host and filename in a separate
confirmation. On confirmation the app requests one download to the public
Downloads directory. Older Android versions or unavailable DownloadManager fail
without retry. The app clears form data on pause/disposal or request, but the
keyboard, Android, network and receiving server may retain copies. Do not enter
private URLs or tokens.

Android owns the transfer, network, redirect handling, notifications and public
file; pressing Firangi's Stop after enqueue does not cancel it. Users can use
Android Downloads to monitor or cancel, verify the source and avoid opening
untrusted files. Firangi does not verify redirect destinations or DNS, enforce a
file-size limit, inspect content, confirm integrity or install a file. Android
may follow redirects to insecure or unexpected destinations. An existing filename
may cause failure. The initial URL syntax and filename validation are not proof
of safety, authenticity, public IP resolution or provider trustworthiness. No
automatic retry or APK verification is claimed.

[Run #53249405703](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53249405703)
built the debug app and exercised 118 emulator cases with no skips. Three UI
cases used an injected fake enqueuer to check confirmation/cancel, invalid and
stale requests, and unavailable-manager behavior. An additional API 35 emulator
case called the real app DownloadManager adapter to download GitHub's public
favicon over HTTPS, checked a nonempty downloaded file, then removed the request
and file through DownloadManager. The test is network-dependent: a GitHub or
emulator network outage can fail it. It is one fixed public endpoint, not a
physical-device, OEM, redirect-policy, large-file, integrity or arbitrary-provider
review. No user's URL or file was used for the test. The GitHub favicon is
untrusted test data and is never executed.

## In-screen status and removal — limited emulator tests

Source changes now retain only the latest DownloadManager ID in memory while
this screen remains open. A user can manually query a sanitized status or review
a separate confirmation before requesting removal. Android's removal can delete
the file even if it has already completed, and does not guarantee secure
removal. An uncertain result is not automatically repeated; the user is directed
to Android Downloads. Forgetting the control, pausing, or closing the screen
clears the ID without cancelling the system download. Submission, query and
removal run off the main thread; the UI invalidates late results on pause.
Already-sent system calls can still finish after pause or Stop. [Run #53303896275](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53303896275)
built these changes and passed eight UI cases using injected fake download
controllers, plus one separate real fixed-public-file DownloadManager test. The
fake status/removal cases do not establish actual provider/OEM behavior.
