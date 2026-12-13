import logo from "../assets/brand/athar-logo-white.png";

/**
 * Official logo, transparent PNG, no background tile.
 * The artwork is never recoloured, redrawn, cropped or stretched. The source PNG has built-in
 * margin and an opaque white background; a trimmed/reversed asset from the designer would replace this.
 */
export function LogoTile({ size = 72 }: { size?: number }) {
  return (
    <span className="inline-flex items-center justify-center">
      <img src={logo} alt="ATHAR أثر" width={size} height={size} style={{ height: size, width: "auto" }} />
    </span>
  );
}
