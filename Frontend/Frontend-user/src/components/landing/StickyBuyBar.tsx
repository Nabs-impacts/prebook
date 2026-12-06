import { useEffect, useState } from "react";
import { BuyButton } from "./BuyButton";

interface StickyBuyBarProps {
  label: string;
  onBuy: () => void;
  hidden: boolean;
}

export function StickyBuyBar({ label, onBuy, hidden }: StickyBuyBarProps) {
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    const sentinel = document.getElementById("hero-sentinel");
    if (!sentinel) {
      return;
    }
    const observer = new IntersectionObserver(
      (entries) => {
        const entry = entries[0];
        if (!entry) {
          return;
        }
        setVisible(!entry.isIntersecting && entry.boundingClientRect.top < 0);
      },
      { threshold: 0 },
    );
    observer.observe(sentinel);
    return () => observer.disconnect();
  }, []);

  const shown = visible && !hidden;

  return (
    <div
      className={shown ? "sticky-buy is-visible" : "sticky-buy"}
      aria-hidden={!shown}
    >
      <BuyButton label={label} onClick={onBuy} />
    </div>
  );
}
