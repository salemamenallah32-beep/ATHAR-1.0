import logo from "../assets/brand/athar-logo-white.png";

/**
 * The OFFICIAL ATHAR logo, used unmodified (never redrawn, recoloured, cropped or stretched).
 * Source asset: 1024x1024 RGB PNG with an opaque white background, symbol + Latin + Arabic wordmark.
 * Limitations of this asset: no transparency and no dark-background variant, so use it only on
 * white surfaces. Ask the designer for SVG / transparent / white versions before using it elsewhere.
 * The artwork has generous built-in margin; size is set by height only so the ratio is preserved.
 */
export function Wordmark({ size = 64 }: { size?: number }) {
  return (
    <img src={logo} alt="ATHAR أثر" width={size} height={size} style={{ height: size, width: "auto" }} />
  );
}
