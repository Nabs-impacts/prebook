import { Check } from "lucide-react";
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
  isFree?: boolean;
}

export function PricingSection({
  pricing,
  price,
  brandMark,
  productName,
  paymentsEnabled,
  onBuy,
  isFree = false,
}: PricingSectionProps) {
  const formattedPrice = isFree
    ? pricing.freePriceLabel
    : formatPrice(price);
  const priceLines = isFree ? pricing.freePriceLines : pricing.priceLines;
  const ctaLabel = isFree ? pricing.freeCtaLabel : pricing.ctaLabel;
  const priceClassName =
    formattedPrice.length > 6 ? "pricing-price is-long" : "pricing-price";
  const urgency = isFree
    ? pricing.freeUrgency
    : pricing.urgencyTemplate.replace("{price}", formattedPrice);
  const purchaseDisabled = !isFree && !paymentsEnabled;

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
            {priceLines.map((line) => (
              <p className="pricing-line" key={line}>
                {line}
              </p>
            ))}
          </div>
          <p className={priceClassName}>{formattedPrice}</p>
        </div>

        {purchaseDisabled ? (
          <p className="pricing-disabled">{pricing.paymentsDisabled}</p>
        ) : null}

        <BuyButton
          label={ctaLabel}
          onClick={onBuy}
          variant="light"
          className="pricing-cta"
          disabled={purchaseDisabled}
        />

        {!isFree && pricing.guarantee ? (
          <p className="pricing-guarantee">
            <Check size={15} aria-hidden="true" /> {pricing.guarantee}
          </p>
        ) : null}

        <p className="pricing-urgency">{urgency}</p>
        <p className="pricing-disclaimer">{pricing.disclaimer}</p>
      </div>
    </section>
  );
}
