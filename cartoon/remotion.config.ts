import { Config } from "@remotion/cli/config";
import fs from "fs";
// Eigener Chrome nur, wenn vorhanden; sonst lädt Remotion seine eigene Headless-Shell.
const chrome = process.env.REMOTION_CHROME || "/usr/bin/google-chrome";
if (fs.existsSync(chrome)) Config.setBrowserExecutable(chrome);
Config.setVideoImageFormat("jpeg");
Config.setPublicDir("public");
