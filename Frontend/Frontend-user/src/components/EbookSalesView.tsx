import { useCallback, useState } from "react";
import { useSiteSettings } from "../context/SettingsContext";
import { provisionalLandingContent } from "../content/landing";
import { useEbookSeo } from "../hooks/useEbookSeo";
import type { EbookDetail } from "../types/api";
import { BonusSection } from "./landing/BonusSection";
import { CheckoutDialog } from "./landing/CheckoutDialog";
import { FaqSection } from "./landing/FaqSection";
import { HeroSection } from "./landing/HeroSection";
import { LandingFooter } from "./landing/LandingFooter";
import { PathSection } from "./landing/PathSection";
import { PricingSection } from "./landing/PricingSection";
import { RevealBlock } from "./landing/RevealBlock";
import { SalesHeader } from "./landing/SalesHeader";
import { SocialProofSection } from "./landing/SocialProofSection";
import { StickyBuyBar } from "./landing/StickyBuyBar";
import { StrongMessageSection } from "./landing/StrongMessageSection";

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
      <SalesHeader
        creator={content.creator}
        ctaLabel={
          isFree
            ? content.hero.freeHeaderCtaLabel
            : content.hero.headerCtaLabel
        }
      />

      <main className="landing-main">
        <div className="landing-column">
          <HeroSection hero={content.hero} ebook={ebook} isFree={isFree} />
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
