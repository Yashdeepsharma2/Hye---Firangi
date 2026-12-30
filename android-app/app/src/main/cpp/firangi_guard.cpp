#include <jni.h>
#include <algorithm>
#include <cctype>
#include <fstream>
#include <string>
#include "obf_strings.h"

namespace {
constexpr jint kSignerMismatch = 1;
constexpr jint kDebugger = 2;
constexpr jint kInstrumentation = 4;
constexpr jint kUnavailable = 8;

bool valid_digest(const std::string& value) {
    return value.size() == 64 && std::all_of(value.begin(), value.end(), [](unsigned char c) {
        return (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f');
    });
}

jint environment_signals() {
    jint flags = 0;
    std::ifstream status("/proc/self/status");
    std::string line;
    bool found = false;
    while (std::getline(status, line)) {
        if (line.rfind("TracerPid:", 0) == 0) {
            found = true;
            const auto position = line.find_first_of("0123456789", 10);
            if (position == std::string::npos) flags |= kUnavailable;
            else {
                const auto end = line.find_first_not_of("0123456789", position);
                const auto digits = line.substr(position, end - position);
                if (digits.find_first_not_of('0') != std::string::npos) flags |= kDebugger;
            }
            break;
        }
    }
    if (!found) flags |= kUnavailable;
    std::ifstream maps("/proc/self/maps");
    if (!maps) return flags | kUnavailable;
    while (std::getline(maps, line)) {
        std::transform(line.begin(), line.end(), line.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
        if (line.find("frida") != std::string::npos || line.find("xposed") != std::string::npos ||
            line.find("substrate") != std::string::npos || line.find("zygisk") != std::string::npos) {
            flags |= kInstrumentation;
        }
    }
    if (maps.bad()) flags |= kUnavailable;
    return flags;
}
}

extern "C" JNIEXPORT jint JNICALL
Java_com_firangi_agent_core_security_NativeGuard_nativeConfigurationVersion(JNIEnv*, jobject) {
    return firangi::kConfigurationVersion;
}

extern "C" JNIEXPORT jstring JNICALL
Java_com_firangi_agent_core_security_NativeGuard_nativePublicLabel(JNIEnv* env, jobject) {
    return env->NewStringUTF(firangi::kPublicLabel);
}

extern "C" JNIEXPORT jint JNICALL
Java_com_firangi_agent_core_security_NativeGuard_nativeInspect(JNIEnv* env, jobject, jstring signer, jstring expected) {
    jint flags = environment_signals();
    if (signer == nullptr || expected == nullptr) return flags | kUnavailable;
    const char* a = env->GetStringUTFChars(signer, nullptr);
    if (a == nullptr) return flags | kUnavailable;
    const char* b = env->GetStringUTFChars(expected, nullptr);
    if (b == nullptr) { env->ReleaseStringUTFChars(signer, a); return flags | kUnavailable; }
    const std::string actual(a), target(b);
    env->ReleaseStringUTFChars(signer, a);
    env->ReleaseStringUTFChars(expected, b);
    if (!valid_digest(actual) || !valid_digest(target)) return flags | kUnavailable;
    if (actual != target) flags |= kSignerMismatch;
    return flags;
}
