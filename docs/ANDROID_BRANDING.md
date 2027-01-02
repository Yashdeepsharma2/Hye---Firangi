# Android branding

The launcher and in-app logo use the image supplied by the user, converted from
PNG to WebP. `drawable-nodpi/firangi_logo.webp` is the 1024 × 1024 in-app
artwork. On the sign-in and home screens it appears next to the existing text
app name; the image is decorative to avoid announcing the name twice.

`mipmap-*/ic_launcher.webp` holds density-specific legacy artwork. On Android
8+ the adaptive icon uses a dark-blue background and a transparent, rounded
foreground (`ic_launcher_foreground.webp`); the original design is inset to
reduce clipping across launcher masks. Text in the supplied image is inherently
small at launcher size and may not be readable; launcher shape, insets, animation
and colors can vary by device. There is no adaptive monochrome/themed icon.

The new resources are included in the development debug APK from
[run #53303893901](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53303893901).
Static resource checks and Android debug assembly passed. Launcher rendering,
accessibility and physical-device verification are still pending; old APKs retain
their original artwork.
