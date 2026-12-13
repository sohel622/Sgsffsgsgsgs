[app]

title = Globe Craft
package.name = globecraft
package.domain = ai.sarvam

source.dir = .
source.include_exts = py,png,jpg,json,so,cpp,h,txt,md
source.include_patterns = libs/*/*.so
source.exclude_dirs = tests,cpp,tools,.github,demo

version = 1.0.0

requirements = python3,kivy==2.3.0,numpy

orientation = landscape
fullscreen = 1

android.api = 34
android.minapi = 24
android.build_tools = 34.0.0
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
android.private_storage = True

# The C++ core is compiled by tools/build_native.sh and dropped in here.
android.add_libs_arm64_v8a = libs/arm64-v8a/libglobecore.so
android.add_libs_armeabi_v7a = libs/armeabi-v7a/libglobecore.so

p4a.branch = master

[buildozer]

log_level = 2
warn_on_root = 1
