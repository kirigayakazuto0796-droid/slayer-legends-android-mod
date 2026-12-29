plugins {
    id("com.android.application")
}

android {
    namespace = "org.slayerlegends.offlineprofile"
    compileSdk = 35

    defaultConfig {
        applicationId = "org.slayerlegends.offlineprofile"
        minSdk = 23
        targetSdk = 34
        versionCode = 1
        versionName = "1.0"
    }
}

val offlineUi = layout.projectDirectory.file("../../offline-app/index.html")

val copyOfflineUi by tasks.registering(Copy::class) {
    from(offlineUi)
    into(layout.projectDirectory.dir("src/main/assets"))
    rename { "index.html" }
}

tasks.named("preBuild").configure {
    dependsOn(copyOfflineUi)
}

tasks.named("clean").configure {
    doLast {
        project.delete(layout.projectDirectory.dir("src/main/assets"))
    }
}

tasks.configureEach {
    if (name.startsWith("assemble")) {
        inputs.file(offlineUi)
    }
}
