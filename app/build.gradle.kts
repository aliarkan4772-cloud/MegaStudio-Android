plugins { id("com.android.application") }

android {
    namespace = "ir.megastudio.app"
    compileSdk = 35

    defaultConfig {
        applicationId = "ir.megastudio.app"
        minSdk = 23
        targetSdk = 35
        versionCode = 1
        versionName = "1.0"
    }

    buildTypes {
        release { isMinifyEnabled = false }
    }
}

dependencies {
    implementation("androidx.appcompat:appcompat:1.7.0")
}
