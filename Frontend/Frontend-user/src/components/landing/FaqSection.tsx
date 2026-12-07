import { useState } from "react";
import type { LandingFaq } from "../../content/landing";
import { RichText } from "./RichText";

interface FaqSectionProps {
  faq: LandingFaq;
}

export function FaqSection({ faq }: FaqSectionProps) {
  const [openIndex, setOpenIndex] = useState<number | null>(null);

  return (
    <section className="landing-section faq" aria-labelledby="faq-title">
      <h2 className="section-title" id="faq-title">
        {faq.title}
      </h2>
      <div className="faq-list">
        {faq.items.map((item, index) => {
          const isOpen = openIndex === index;
          const panelId = `faq-panel-${index}`;
          const buttonId = `faq-button-${index}`;
          return (
            <div className="faq-item" key={item.question}>
              <h3 className="faq-question">
                <button
                  type="button"
                  className="faq-toggle"
                  id={buttonId}
                  aria-expanded={isOpen}
                  aria-controls={panelId}
                  onClick={() => setOpenIndex(isOpen ? null : index)}
                >
                  <span>{item.question}</span>
                  <span
                    className={isOpen ? "faq-icon is-open" : "faq-icon"}
                    aria-hidden="true"
                  >
                    {isOpen ? "−" : "+"}
                  </span>
                </button>
              </h3>
              <div
                className={isOpen ? "faq-panel is-open" : "faq-panel"}
                id={panelId}
                role="region"
                aria-labelledby={buttonId}
                aria-hidden={!isOpen}
              >
                <div className="faq-panel-inner">
                  <div className="faq-panel-body">
                    {item.paragraphs ? (
                      item.paragraphs.map((runs, pIndex) => (
                        <p key={`faq-p-${pIndex}`}>
                          <RichText runs={runs} />
                        </p>
                      ))
                    ) : (
                      <p>{item.answer}</p>
                    )}
                  </div>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
