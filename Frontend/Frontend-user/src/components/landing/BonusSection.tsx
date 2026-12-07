import type { LandingBonuses } from "../../content/landing";
import { RichText } from "./RichText";
import { ValueTag } from "./ValueTag";

interface BonusSectionProps {
  bonuses: LandingBonuses;
}

export function BonusSection({ bonuses }: BonusSectionProps) {
  return (
    <section className="bonus-section" aria-labelledby="bonus-title">
      <h2 className="section-title" id="bonus-title">
        {bonuses.title}
      </h2>
      <div className="bonus-list">
        {bonuses.items.map((item, index) => (
          <article className="bonus-card" key={`bonus-${index}`}>
            <h3 className="bonus-title">
              <span aria-hidden="true">{item.emoji}</span> {item.title}
            </h3>
            <p className="bonus-description">
              <RichText runs={item.description} />
            </p>
            <ValueTag value={item.value} />
          </article>
        ))}
      </div>
    </section>
  );
}
