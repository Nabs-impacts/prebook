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
  const urgency = pricing.urgencyTemplate.replace("{price}", formattedPrice);

  return (
    <section className="landing-section" aria-labelledby="pricing-title">
      <div className="pricing-card">
        <div className="pricing-brand-row">
          <span className="pricing-logo" aria-hidden="true">
            {brandMark}
          </span>
          <h2 className="pricing-product-name" id="pricing-title">
            {productName}
          </h2>
        </div>

        <div className="pricing-row pricing-total-row">
          <span className="pricing-label">{pricing.valueTotalLabel}</span>
          <span className="pricing-value-total">{pricing.valueTotal}</span>
        </div>

        <div className="pricing-divider" />

        <div className="pricing-price-row">
          <div className="pricing-price-meta">
            <p className="pricing-label">{pricing.priceLabel}</p>
            {pricing.priceLines.map((line) => (
              <p className="pricing-line" key={line}>
                {line}
              </p>
            ))}
          </div>
          <p className="pricing-price">{formattedPrice}</p>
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
