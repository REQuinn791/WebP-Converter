WebP Converter 1.3 - standalone build kit

The converter source is unchanged from the tested v1.3. This kit is not a compiled application.

MAC: Install Python 3.12 from python.org if needed. Extract this folder. In Terminal type cd followed by a space, drag the extracted folder into Terminal, press Enter, then run:
  bash Build-Mac.command
The app appears in dist. Move it to Applications. Build on each processor architecture you intend to distribute to.

WINDOWS: Install Python 3.12, extract the folder, double-click Build-Windows.bat. The executable appears in dist.

Both build scripts require internet access to install dependencies. The resulting application does not require Python or internet access. Builds are not signed/notarized; OS security prompts may appear. Do not bypass warnings for untrusted files.

OPTIONAL CI: Upload the contents (including hidden .github directory) to a GitHub repository, enable Actions, and manually run Build desktop apps. Download the artifacts after successful builds. Runner availability may vary.

TEST: Launch on the target OS; convert JPEG and DNG; test drag/drop, HEIC, batch, custom dimensions and size limits. Native builds have not been tested in this environment.
