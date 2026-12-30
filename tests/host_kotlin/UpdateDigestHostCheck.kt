import com.firangi.agent.core.security.UpdateDigestPreview
import java.io.File

fun main(args: Array<String>) {
    val dir = File(args.single())
    val file = File(dir, "example.bin")
    file.writeText("abc", Charsets.UTF_8)
    val expected = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    check(UpdateDigestPreview.matches(file, expected))
    check(!UpdateDigestPreview.matches(file, "0".repeat(64)))
    check(!UpdateDigestPreview.matches(file, expected.uppercase()))
    check(!UpdateDigestPreview.matches(file, expected.dropLast(1)))
    check(!UpdateDigestPreview.matches(file, "g".repeat(64)))
    check(!UpdateDigestPreview.matches(dir, expected))
    check(!UpdateDigestPreview.matches(File(dir, "missing"), expected))
    file.writeText("abc\n", Charsets.UTF_8)
    check(!UpdateDigestPreview.matches(file, expected))
    file.writeBytes(byteArrayOf())
    check(!UpdateDigestPreview.matches(file, expected))
    println("Local synthetic digest comparison passed; no release, download, signature or installation tested.")
}
