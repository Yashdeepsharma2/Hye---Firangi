# Synthetic Android release fixture

The manual backend workflow calls `android-synthetic-release-check.yml`, which
runs `android-app/tools/check_synthetic_release.sh` on a disposable runner. Run
[#53032080622](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53032080622)
at `2c67d6b` passed the original fixture and all other manual jobs. The extended
[#53071142417](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53071142417)
at `29db568` additionally verified split-install lockout; debug instrumentation
reported 101 cases, zero failures/skips. Earlier fixture runs failed while the
release build and checks were being developed; they are not passing evidence.

The job first checks that missing release network and integrity settings are
rejected. It creates an ephemeral test-only signing key, uses non-deployment
placeholder pins and URLs, builds an unsigned minified prod-flavor APK, obtains
its DEX aggregate, and builds again with that aggregate embedded as an asset.
The fixture inspects the test asset, DEX consistency, R8 mapping, a reachable JNI
method string and the named native ELF for each configured ABI. It checks one
unused resource canary against the debug and release APKs, plus selected merged
manifest attributes and components. Finally it signs with the throwaway key,
checks that signature locally, installs only on an API 35 x86_64 emulator, and
checks that the local integrity guard allows the sign-in screen. It then uninstalls
the base, installs it with a separately signed synthetic feature split using the
same throwaway key, confirms the split is installed, and checks the unavailable
lockout. The policy rejects split installs until a reviewed format covers every
installed split; it does not claim to verify such formats. A cleanup trap
removes temporary key and artifacts; no APK or key is uploaded or published.

The release build previously failed because AGP lint consumed generated assets
without a dependency, and R8 could not find Tink's error-prone annotation types.
The Gradle configuration now associates the generated asset task and explicitly
orders lint tasks, and supplies the annotation dependency. The first successful
fixture build is the evidence above; failures during diagnostics remain visible
in the workflow history.

## Boundaries

The fixture is **not** the official release pipeline, real signing identity,
production HTTPS configuration, independent attestation, production artifact,
security review, full manifest/resource or translation audit, physical-device
or all-ABI runtime test. Four ELF headers are not proof of execution on all four
architectures. The native string check is not a DEX semantic proof; the emulator
launch additionally exercises this one release guard path. The resource canary
is not a complete resource inventory. The two-pass check does not establish
reproducibility across toolchains. The script contains public synthetic values
and must not be pointed at actual release credentials. Official signing,
publication, device coverage, deployment configuration and remaining roadmap
items stay pending in `panding.md`.
