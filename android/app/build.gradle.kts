plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

// Model và trang mẫu dùng chung với trang demo web, không chép thêm bản thứ hai vào repo.
val bundledFiles = layout.buildDirectory.dir("generated/ocr-assets")
val copyBundledFiles by tasks.registering(Sync::class) {
    from("../../web") {
        include("sample.jpg", "models/det.onnx", "models/rec.onnx", "models/dict.txt", "models/LICENSE")
    }
    into(bundledFiles)
    doLast {
        for (name in listOf("det.onnx", "rec.onnx", "dict.txt")) {
            check(bundledFiles.get().file("models/$name").asFile.exists()) { "Thiếu web/models/$name, xem android/README.md" }
        }
    }
}

android {
    namespace = "io.github.pnthang04.ocrrt"
    compileSdk = 35

    defaultConfig {
        applicationId = "io.github.pnthang04.ocrrt"
        minSdk = 28
        targetSdk = 35
        versionCode = 3
        versionName = "0.3"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        // Máy ảo trong CI cần x86_64; bản cho điện thoại chỉ cần arm64.
        ndk { abiFilters += (findProperty("abi") as String? ?: "arm64-v8a").split(",") }
    }
    buildTypes {
        release {
            // Khoá debug đủ để tự cài thử. Chưa phải khoá để đưa lên Play Store.
            signingConfig = signingConfigs.getByName("debug")
        }
    }
    testBuildType = "release"
    sourceSets["main"].assets.srcDir(bundledFiles)
    packaging { jniLibs { useLegacyPackaging = true } } // nén thư viện ONNX Runtime để file APK nhỏ hơn
    androidResources { noCompress += "onnx" }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    lint { checkReleaseBuilds = false }
}

tasks.named("preBuild") { dependsOn(copyBundledFiles) }

dependencies {
    implementation("androidx.activity:activity-ktx:1.9.3")
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("com.microsoft.onnxruntime:onnxruntime-android:1.31.1")
    testImplementation("junit:junit:4.13.2")
    androidTestImplementation("androidx.test:runner:1.6.2")
    androidTestImplementation("androidx.test:core-ktx:1.6.1")
    androidTestImplementation("androidx.test.ext:junit:1.2.1")
}
