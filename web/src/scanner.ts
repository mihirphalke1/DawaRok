import wasm from "zxing-wasm/reader/zxing_reader.wasm?url";
import { prepareZXingModule, readBarcodes, type ReaderOptions } from "zxing-wasm/reader";

// The reader is served by this app, not by a CDN, and pictures never leave the device.
prepareZXingModule({ overrides: { locateFile: (path: string, prefix: string) => (path.endsWith(".wasm") ? wasm : prefix + path) } });
const formats: ReaderOptions["formats"] = ["QRCode", "MicroQRCode", "DataMatrix", "Code128", "DataBarExp", "EAN13", "EAN8", "UPCA", "ITF14"];

/** The text of the code in a picture. When a pack carries several, one that holds data is worth more than a plain product barcode. */
export async function readCode(picture: Blob | ImageData, hard = false): Promise<string | null> {
  const found = (await readBarcodes(picture, { formats, tryHarder: hard, tryRotate: true, tryInvert: hard, tryDownscale: true, maxNumberOfSymbols: 4 })).filter((r) => r.isValid && r.text);
  const rich = found.find((r) => /QR|Matrix|128|DataBar/i.test(String(r.format)));
  return (rich ?? found[0])?.text ?? null;
}
