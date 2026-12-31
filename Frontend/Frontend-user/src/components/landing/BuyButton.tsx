import { ArrowRight } from "lucide-react";

interface BuyButtonProps {
  label: string;
  onClick: () => void;
  variant?: "primary" | "light";
  className?: string;
  disabled?: boolean;
}

export function BuyButton({
  label,
  onClick,
  variant = "primary",
  className,
  disabled = false,
}: BuyButtonProps) {
  const classes = ["buy-button", variant === "light" ? "buy-button-light" : "", className ?? ""]
    .filter(Boolean)
    .join(" ");
  return (
    <button type="button" className={classes} onClick={onClick} disabled={disabled}>
      <span>{label}</span>
      <span aria-hidden="true" className="buy-button-arrow">
        <ArrowRight size={18} />
      </span>
    </button>
  );
}
