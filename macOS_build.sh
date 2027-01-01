#!/bin/zsh

APP_NAME="qtFractals"

# Compile Designer files (*.ui) to Python files

echo "Compiling Designer files (*.ui) to Python files..."
for f in *.ui(.N); do [[ $f -nt ${f:r}_ui.py ]] && pyside6-uic "$f" -o "${f:r}_ui.py"; done

# Build app icons mor macOS and Windows

if [[ "$1" ]]; then

  echo "Building app icons for macOS..."

  PNG_FILE="$1"
  echo "Provided filename: '$PNG_FILE'."

  cd ui

  if [[ ! -f "$PNG_FILE" ]]; then
    echo "ERROR: File '$PNG_FILE' was not found!"
    cd ..
  fi

  if [[ -f "$PNG_FILE" ]]; then

    echo "Creating iconset from '$PNG_FILE'..."

    rm -r icon.iconset
    mkdir icon.iconset

    sips -z 16 16     $PNG_FILE --out icon.iconset/icon_16x16.png
    sips -z 32 32     $PNG_FILE --out icon.iconset/icon_16x16@2x.png
    sips -z 32 32     $PNG_FILE --out icon.iconset/icon_32x32.png
    sips -z 64 64     $PNG_FILE --out icon.iconset/icon_32x32@2x.png
    sips -z 128 128   $PNG_FILE --out icon.iconset/icon_128x128.png
    sips -z 256 256   $PNG_FILE --out icon.iconset/icon_128x128@2x.png
    sips -z 256 256   $PNG_FILE --out icon.iconset/icon_256x256.png
    sips -z 512 512   $PNG_FILE --out icon.iconset/icon_256x256@2x.png
    sips -z 512 512   $PNG_FILE --out icon.iconset/icon_512x512.png
    cp $PNG_FILE icon.iconset/icon_512x512@2x.png

    rm icon.icns
    iconutil -c icns icon.iconset
    rm -r icon.iconset

    # Build app icons for Windows

    echo "Building app icons for Windows..."

    magick $PNG_FILE -define icon:auto-resize=256,48,32,16 icon.ico

    cd ..

  fi

fi

# Compile resources.qrc to resources_rc.py

echo "Compiling resources.qrc to resources_rc.py..."
pyside6-rcc resources.qrc -o resources_rc.py

# Build the application with PyInstaller

echo "Building the application with PyInstaller..."
pyinstaller --noconfirm --windowed --icon=ui/icon.icns --name=$APP_NAME main.py

# Create a DMG file for macOS

echo "Creating a DMG file for macOS..."
cd dist
rm -r dmg_content

mkdir dmg_content
cp -r $APP_NAME.app dmg_content
ln -s /Applications dmg_content/Applications
hdiutil create -volname "$APP_NAME" -srcfolder dmg_content -ov -format UDZO ./$APP_NAME.dmg

rm -r $APP_NAME
rm -r $APP_NAME.app
rm -r dmg_content
cd ..
rm -r build
rmdir main.dist

exit 0