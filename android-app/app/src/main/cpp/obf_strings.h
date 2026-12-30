#ifndef FIRANGI_PUBLIC_CONFIGURATION_H
#define FIRANGI_PUBLIC_CONFIGURATION_H

// Public identifiers only: native code and strings can be extracted from an APK.
// This placeholder intentionally provides no obfuscation or secret storage.
namespace firangi {
inline constexpr int kConfigurationVersion = 1;
inline constexpr char kPublicLabel[] = "firangi-native-v1";
}
#endif
