import { lazy, Suspense, useCallback, useState } from "react";
import { useSiteSettings } from "../context/SettingsContext";
import { provisionalLandingContent } from "../content/landing";
import { useEbookSeo } from "../hooks/useEbookSeo";
import type { EbookDetail } from "../types/api";
import { CheckoutDialog } from "./landing/CheckoutDialog";
import { HeroSection } from "./landing/HeroSection";
import { RevealBlock } from "./landing/RevealBlock";
import { SalesHeader } from "./landing/SalesHeader";
import { StickyBuyBar } from "./landing/StickyBuyBar";

const PathSection = lazy(() =>
  import("./landing/PathSection").then((m) => ({ default: m.PathSection })),
);
const BonusSection = lazy(() =>
  import("./landing/BonusSection").then((m) => ({ default: m.BonusSection })),
);
const PricingSection = lazy(() =>
  import("./landing/PricingSection").then((m) => ({
    default: m.PricingSection,
  })),
);
const SocialProofSection = lazy(() =>
  import("./landing/SocialProofSection").then((m) => ({
    default: m.SocialProofSection,
  })),
);
const StrongMessageSection = lazy(() =>
  import("./landing/StrongMessageSection").then((m) => ({
    default: m.StrongMessageSection,
  })),
);
const FaqSection = lazy(() =>
  import("./landing/FaqSection").then((m) => ({ default: m.FaqSection })),
);
const LandingFooter = lazy(() =>
  import("./landing/LandingFooter").then((m) => ({ default: m.LandingFooter })),
);

interface EbookSalesViewProps {
  ebook: EbookDetail;
}

export function EbookSalesView({ ebook }: EbookSalesViewProps) {
  const settings = useSiteSettings();
  const content = provisionalLandingContent;
  const productName = ebook.title || content.product.name;
  const isFree = ebook.price === 0;
  const [checkoutOpen, setCheckoutOpen] = useState(false);

  useEbookSeo(ebook, content.creator.name);

  const openCheckout = useCallback(() => {
    setCheckoutOpen(true);
  }, []);

  const closeCheckout = useCallback(() => {
    setCheckoutOpen(false);
  }, []);

  return (
    <div className="landing">
      <SalesHeader creator={content.creator} />

      <main className="landing-main">
        <div className="landing-column">
          <HeroSection hero={content.hero} ebook={ebook} isFree={isFree} />
          <Suspense fallback={null}>
            <div className="gridsec">
              <PathSection path={content.path} productName={productName} />
              <RevealBlock>
                <BonusSection bonuses={content.bonuses} />
              </RevealBlock>
            </div>
            <RevealBlock>
              <PricingSection
                pricing={content.pricing}
                price={ebook.price}
                brandMark={content.product.brandMark}
                productName={productName}
                paymentsEnabled={settings.payments_enabled}
                onBuy={openCheckout}
                isFree={isFree}
              />
            </RevealBlock>
            <RevealBlock>
              <SocialProofSection
                socialProof={content.socialProof}
                purchasesCount={ebook.purchases_count}
                showPurchasesCount={settings.show_purchases_count}
                ebookSlug={ebook.slug}
                showReviewsCount={settings.show_reviews_count}
              />
            </RevealBlock>
            <RevealBlock>
              <StrongMessageSection
                message={content.strongMessage}
                isFree={isFree}
              />
            </RevealBlock>
            <RevealBlock>
              <FaqSection faq={content.faq} />
            </RevealBlock>
            <LandingFooter
              footer={content.footer}
              creatorName={content.creator.name}
            />
          </Suspense>
        </div>
      </main>

      <StickyBuyBar
        label={isFree ? content.hero.freeCtaLabel : content.hero.ctaLabel}
        hidden={checkoutOpen}
      />

      <CheckoutDialog
        open={checkoutOpen}
        onClose={closeCheckout}
        ebook={ebook}
        content={content.checkout}
        paymentsEnabled={settings.payments_enabled}
        paymentsDisabledLabel={content.pricing.paymentsDisabled}
        isFree={isFree}
      />
    </div>
  );
}
