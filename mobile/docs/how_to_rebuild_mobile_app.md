### To rebuild React Native app

```commandline
cd C://FreeRealEstate/mobile

npm install

npx expo run:android

cd android

./gradlew clean


./gradlew assembleRelease

./gradlew bundleRelease
```

# If you get error, run this command
$env:JAVA_HOME = "C:\Program Files\Microsoft\jdk-17.0.17.10-hotspot"

### To run in cloud 

```commandline
npx eas build --platform android --profile production
```

### To run logs from mobile app (first connect your device to pc and enable debugging)

```
adb logcat -s ReactNative:V ReactNativeJS:V Metro:V "*:E" | Tee-Object -FilePath app_startup.log
```

$env:JAVA_HOME = "C:\Program Files\Microsoft\jdk-17.0.17.10-hotspot"; ./gradlew assembleRelease
