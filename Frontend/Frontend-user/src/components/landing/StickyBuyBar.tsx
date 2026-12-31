import { useEffect, useState } from "react";
import { ArrowRight } from "lucide-react";

interface StickyBuyBarProps {
  label: string;
  hidden: boolean;
  href?: string;
}

export function StickyBuyBar({
  label,
  hidden,
  href = "#prix",
}: StickyBuyBarProps) {
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    const update = () => {
      const heroCta = document.getElementById("hero-cta");
      const priceBlock = document.getElementById("prix");
      if (!heroCta || !priceBlock) {
        setVisible(false);
        return;
      }
      const pastHero = heroCta.getBoundingClientRect().bottom < 0;
      const priceRect = priceBlock.getBoundingClientRect();
      const onPrice =
        priceRect.top < window.innerHeight && priceRect.bottom > 0;
      setVisible(pastHero && !onPrice);
    };

    update();
    window.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    return () => {
      window.removeEventListener("scroll", update);
      window.removeEventListener("resize", update);
    };
  }, []);

  const shown = visible && !hidden;

  return (
    <div
      className={shown ? "sticky-buy is-visible" : "sticky-buy"}
      aria-hidden={!shown}
    >
      <a href={href} className="buy-button" tabIndex={shown ? undefined : -1}>
        <span>{label}</span>
        <span aria-hidden="true" className="buy-button-arrow">
          <ArrowRight size={18} />
        </span>
      </a>
    </div>
  );
}
