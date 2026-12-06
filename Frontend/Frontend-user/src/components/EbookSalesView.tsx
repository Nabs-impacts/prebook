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
        ctaLabel={content.hero.headerCtaLabel}
        onBuy={openCheckout}
      />

      <main className="landing-main">
        <div className="landing-column">
          <HeroSection hero={content.hero} ebook={ebook} onBuy={openCheckout} />
          <PathSection
            path={content.path}
            productName={productName}
            highlightWords={content.product.highlightWords}
          />
          <BonusSection bonuses={content.bonuses} />
          <PricingSection
            pricing={content.pricing}
            price={ebook.price}
            brandMark={content.product.brandMark}
            productName={productName}
            paymentsEnabled={settings.payments_enabled}
            onBuy={openCheckout}
          />
          <SocialProofSection
            socialProof={content.socialProof}
            purchasesCount={ebook.purchases_count}
            showPurchasesCount={settings.show_purchases_count}
          />
          <StrongMessageSection
            message={content.strongMessage}
            onBuy={openCheckout}
          />
          <FaqSection faq={content.faq} />
          <LandingFooter
            footer={content.footer}
            creatorName={content.creator.name}
          />
        </div>
      </main>

      <StickyBuyBar
        label={content.hero.ctaLabel}
        onBuy={openCheckout}
        hidden={checkoutOpen}
      />

      <CheckoutDialog
        open={checkoutOpen}
        onClose={closeCheckout}
        ebook={ebook}
        content={content.checkout}
        paymentsEnabled={settings.payments_enabled}
        paymentsDisabledLabel={content.pricing.paymentsDisabled}
      />
    </div>
  );
}
