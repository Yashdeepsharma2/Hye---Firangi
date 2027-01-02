# Experimental PDF viewer handoff (unverified)

The local tools source offers a user-selected Android document picker filtered
for PDF and a separate confirmation to open an external viewer chooser. It
sends one selected content URI with a read-only grant, without asking to persist
the grant. Selection is cleared on screen pause after picker completion,
disposal, confirmation, or explicit clear. Stop invalidates a selection made
before it. A chooser launch is not proof the recipient app opened the file.

This is a handoff, **not an in-app PDF renderer or translator**. Firangi does
not inspect file contents or establish that a provider actually returned a PDF.
The selected provider or viewer may use the network; the viewer may retain,
share, or upload a copy, and access cannot be recalled from copies. Passwords,
redaction, safe rendering, file integrity, accessible reading, provider
identity and viewer trust are not verified. Use only a document and viewer you
trust. OS and provider grant lifetime is outside this app's control.

The code and newly written synthetic picker/chooser tests (including a direct
cross-UID test-viewer read-grant fixture) have not been built or run. They do not demonstrate actual picker routing, external viewer delivery,
recipient privacy, physical-device or OEM behavior. Task 556 remains pending
until its required implementation scope and verification are satisfied.
