export default function ServiceIcon({
  icon,
  size = 40,
}: {
  icon: string;
  size?: number;
}) {
  const base =
    "flex items-center justify-center rounded-xl font-bold text-white";
  const style = { width: size, height: size, fontSize: size * 0.42 };

  if (icon === "telegram")
    return (
      <div className={`${base} bg-[#229ED9]`} style={style}>
        ✈
      </div>
    );
  if (icon === "tiktok")
    return (
      <div
        className={`${base} bg-gradient-to-br from-[#ff0050] to-[#00f2ea]`}
        style={style}
      >
        ♪
      </div>
    );
  if (icon === "threads")
    return (
      <div
        className={`${base} border border-border bg-black`}
        style={style}
      >
        @
      </div>
    );
  return (
    <div className={`${base} bg-slate-600`} style={style}>
      ?
    </div>
  );
}
