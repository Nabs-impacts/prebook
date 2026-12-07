import type { LandingPricing } from "../../content/landing";
import { formatPrice } from "../../lib/format";
import { BuyButton } from "./BuyButton";

interface PricingSectionProps {
  pricing: LandingPricing;
  price: number;
  brandMark: string;
  productName: string;
  paymentsEnabled: boolean;
  onBuy: () => void;
}

export function PricingSection({
  pricing,
  price,
  brandMark,
  productName,
  paymentsEnabled,
  onBuy,
}: PricingSectionProps) {
  const formattedPrice = formatPrice(price);
  const priceClassName =
    formattedPrice.length > 6 ? "pricing-price is-long" : "pricing-price";
  const urgency = pricing.urgencyTemplate.replace("{price}", formattedPrice);

  return (
    <section
      className="pricing-section"
      id="prix"
      aria-labelledby="pricing-title"
    >
      <div className="pricing-card">
        <div className="pricing-brand-row">
          <svg
            className="pricing-star-mark"
            width="30"
            height="30"
            viewBox="0 0 120 124"
            aria-hidden="true"
            data-brand={brandMark}
          >
            <path
              d="M60 6 L75 42 L114 45 L84 70 L94 108 L60 87 L26 108 L36 70 L6 45 L45 42 Z"
              fill="#f7b500"
            />
          </svg>
          <h2 className="pricing-product-name" id="pricing-title">
            {productName}
          </h2>
        </div>

        <div className="pricing-row pricing-total-row">
          <span className="pricing-label">{pricing.valueTotalLabel}</span>
          <span className="pricing-value-total">{pricing.valueTotal}</span>
        </div>

        <div className="pricing-price-row">
          <div className="pricing-price-meta">
            <p className="pricing-label">{pricing.priceLabel}</p>
            {pricing.priceLines.map((line) => (
              <p className="pricing-line" key={line}>
                {line}
              </p>
            ))}
          </div>
          <p className={priceClassName}>{formattedPrice}</p>
        </div>

        {!paymentsEnabled ? (
          <p className="pricing-disabled">{pricing.paymentsDisabled}</p>
        ) : null}

        <BuyButton
          label={pricing.ctaLabel}
          onClick={onBuy}
          variant="light"
          className="pricing-cta"
          disabled={!paymentsEnabled}
        />

        {pricing.guarantee ? (
          <p className="pricing-guarantee">
            <span aria-hidden="true">✓</span> {pricing.guarantee}
          </p>
        ) : null}

        <p className="pricing-urgency">{urgency}</p>
        <p className="pricing-disclaimer">{pricing.disclaimer}</p>
      </div>
    </section>
  );
}
