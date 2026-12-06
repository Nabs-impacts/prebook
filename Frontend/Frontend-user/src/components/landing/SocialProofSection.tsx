import type { LandingSocialProof } from "../../content/landing";
import { TestimonialCarousel } from "./TestimonialCarousel";

interface SocialProofSectionProps {
  socialProof: LandingSocialProof;
  purchasesCount: number | null;
  showPurchasesCount: boolean;
}

export function SocialProofSection({
  socialProof,
  purchasesCount,
  showPurchasesCount,
}: SocialProofSectionProps) {
  const showCount = showPurchasesCount && purchasesCount !== null;
  const formattedCount = showCount
    ? new Intl.NumberFormat("fr-FR").format(purchasesCount)
    : "";

  return (
    <section
      className="landing-section social-proof"
      aria-labelledby="social-title"
    >
      <h2 className="social-title" id="social-title">
        {socialProof.title}
      </h2>

      {showCount ? (
        <div className="social-count">
          <p className="social-count-number">{formattedCount}</p>
          <p className="social-count-caption">{socialProof.countCaption}</p>
        </div>
      ) : null}

      <TestimonialCarousel
        testimonials={socialProof.testimonials}
        previousLabel={socialProof.previousLabel}
        nextLabel={socialProof.nextLabel}
        slideLabelTemplate={socialProof.slideLabelTemplate}
        dotLabelTemplate={socialProof.dotLabelTemplate}
        regionLabel={socialProof.title}
      />
    </section>
  );
}
