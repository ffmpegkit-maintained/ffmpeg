plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

// ⚠️ One output directory per tier under test, on request.
//
// Measured 2026-09-25 on Windows: after a run, `app-debug.apk` stays locked by a
// resident Java process (Gradle daemons shown as STOPPED leave live processes
// behind). The next run fails to delete it --
//
//   java.io.IOException: Unable to delete directory '…/app/build/outputs/apk/debug'
//
// -- and nine tiers were lost that way, to a cause with nothing to do with the
// product being measured. Rather than fight the lock, we stop rewriting the same
// path: `-PbuildTag=<tier>` gives each run its own output.
val buildTag: String? = providers.gradleProperty("buildTag").orNull
if (buildTag != null) {
    layout.buildDirectory.set(layout.projectDirectory.dir("build-$buildTag"))
}

android {
    namespace = "dev.ffmpegkit.smoke"
    compileSdk = 35
    defaultConfig {
        applicationId = "dev.ffmpegkit.smoke"
        minSdk = 24
        targetSdk = 35
        versionCode = 1
        versionName = "1.0"
        // The 8.1 gpl AAR is arm64 ONLY: an x86_64 emulator cannot load it.
        // The Maven artifacts carry arm64-v8a AND x86_64; we keep both so the same APK
        // can run on the phone and on the emulator. The paid one has arm64 only, and AGP
        // then settles for what it finds.
        ndk { abiFilters += listOf("arm64-v8a", "x86_64") }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }

    // ⚠️ NO useLegacyPackaging here, and that is deliberate.
    //
    // J'ai commence par l'ajouter. L'emulateur refusait de charger certains paliers --
    //
    //   dlopen failed: can't enable GNU RELRO protection for
    //   ".../base.apk!/lib/x86_64/libavdevice.so": Out of memory
    //
    // -- one tier passed, the next did not, and I put it down to packaging: .so
    // files mapped from the APK rather than extracted to disk.
    // Extraction did indeed make the message go away.
    //
    // That was wrong. The cause was in the product: PT_GNU_RELRO overran the last
    // PT_LOAD on the small libraries, as the NDK r26c lld computed it, and
    // "Out of memory" is the word mprotect uses for "invalid range".
    // 7 of the 9 tiers on the 6.0 and 7.1 lines would not load, on any device.
    //
    // So extraction was not noise suppression: it was a workaround that MASKED the
    // very defect we were looking for. The harness stays on default packaging -- the
    // packaging of any application that consumes us -- so that this defect can be seen
    // again if it ever comes back.
}

// The AAR under test arrives by VALUE, never as a copy inside the tree.
//
// This harness also tests paid tiers. On a public repository, an AAR copied into
// `app/libs/` is protected only by a .gitignore line -- and a CI guard would not
// protect it: it runs AFTER the push, when the file is already public, and a
// history rewrite does not really purge GitHub (this project learned that in
// July 2026). So the file must never enter the tree at all.
//
//     ./gradlew :app:assembleDebug -PtestAar=D:/chemin/vers/ffmpeg-kit.aar
//
// Same move as the Jokobee SDK's `bench` module, which measures the AAR delivered
// through `-PbenchAar=<path>` for the same reason.
//
// `app/libs/` stays accepted as a fallback for a manual trial, and stays gitignored.
val testAar: String? = providers.gradleProperty("testAar").orNull

dependencies {
    if (testAar != null) {
        implementation(files(testAar))
    } else {
        implementation(fileTree("libs") { include("*.aar") })
    }
    implementation("com.arthenica:smart-exception-java:0.2.1")
}
