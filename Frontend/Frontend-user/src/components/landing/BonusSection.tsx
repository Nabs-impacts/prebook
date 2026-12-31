import { FlaskConical, Map } from "lucide-react";
import type { LandingBonuses } from "../../content/landing";
import { RichText } from "./RichText";
import { ValueTag } from "./ValueTag";

const BONUS_ICONS = {
  map: Map,
  flask: FlaskConical,
} as const;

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
        {bonuses.items.map((item, index) => {
          const Icon = BONUS_ICONS[item.icon];
          return (
            <article className="bonus-card" key={`bonus-${index}`}>
              <h3 className="bonus-title">
                <Icon size={18} aria-hidden="true" /> {item.title}
              </h3>
              <p className="bonus-description">
                <RichText runs={item.description} />
              </p>
              <ValueTag value={item.value} />
            </article>
          );
        })}
      </div>
    </section>
  );
}
