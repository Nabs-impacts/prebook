import {
  useEffect,
  useRef,
  useState,
  type FormEvent,
  type KeyboardEvent as ReactKeyboardEvent,
} from "react";
import { createPortal } from "react-dom";
import { useNavigate } from "react-router-dom";
import { ApiError } from "../../api/client";
import { createOrder } from "../../api/endpoints";
import type { LandingCheckout } from "../../content/landing";
import { formatPrice } from "../../lib/format";
import type { EbookDetail } from "../../types/api";

interface CheckoutDialogProps {
  open: boolean;
  onClose: () => void;
  ebook: EbookDetail;
  content: LandingCheckout;
  paymentsEnabled: boolean;
  paymentsDisabledLabel: string;
}

export function CheckoutDialog({
  open,
  onClose,
  ebook,
  content,
  paymentsEnabled,
  paymentsDisabledLabel,
}: CheckoutDialogProps) {
  const navigate = useNavigate();
  const dialogRef = useRef<HTMLDivElement | null>(null);
  const nameInputRef = useRef<HTMLInputElement | null>(null);
  const idempotencyRef = useRef<{ signature: string; key: string } | null>(null);

  const [buyerName, setBuyerName] = useState("");
  const [buyerEmail, setBuyerEmail] = useState("");
  const [buyerPhone, setBuyerPhone] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) {
      return;
    }
    const originalOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const timer = window.setTimeout(() => {
      nameInputRef.current?.focus();
    }, 30);
    const onKeyDown = (event: globalThis.KeyboardEvent) => {
      if (event.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => {
      document.body.style.overflow = originalOverflow;
      window.clearTimeout(timer);
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [open, onClose]);

  const handleKeyDown = (event: ReactKeyboardEvent<HTMLDivElement>) => {
    if (event.key !== "Tab") {
      return;
    }
    const dialog = dialogRef.current;
    if (!dialog) {
      return;
    }
    const focusable = Array.from(
      dialog.querySelectorAll<HTMLElement>(
        'button:not([disabled]), [href], input:not([disabled]), select, textarea, [tabindex]:not([tabindex="-1"])',
      ),
    );
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (!first || !last) {
      return;
    }
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  };

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);

    if (!paymentsEnabled) {
      setError(paymentsDisabledLabel);
      return;
    }

    const trimmedName = buyerName.trim();
    const trimmedEmail = buyerEmail.trim();
    const trimmedPhone = buyerPhone.trim();
    if (!trimmedName || !trimmedEmail || !trimmedPhone) {
      setError(content.validationError);
      return;
    }
    const compactPhone = trimmedPhone.replace(/[\s.\-()]+/g, "");
    let phoneDigits = compactPhone;
    if (compactPhone.startsWith("+227")) {
      phoneDigits = compactPhone.slice(4);
    } else if (compactPhone.startsWith("00227")) {
      phoneDigits = compactPhone.slice(5);
    } else if (compactPhone.startsWith("227") && compactPhone.length === 11) {
      phoneDigits = compactPhone.slice(3);
    }
    if (!/^\d{8}$/.test(phoneDigits)) {
      setError(content.phoneValidationError);
      return;
    }

    const signature = `${ebook.slug}|${trimmedName}|${trimmedEmail.toLowerCase()}|${trimmedPhone}`;
    if (!idempotencyRef.current || idempotencyRef.current.signature !== signature) {
      idempotencyRef.current = { signature, key: crypto.randomUUID() };
    }

    setSubmitting(true);
    try {
      const created = await createOrder(
        {
          ebook_slug: ebook.slug,
          buyer_name: trimmedName,
          buyer_email: trimmedEmail,
          buyer_phone: trimmedPhone,
        },
        idempotencyRef.current.key,
      );
      idempotencyRef.current = null;
      sessionStorage.setItem(
        `ebook_order_${created.public_id}`,
        JSON.stringify({ email: trimmedEmail, ebookTitle: ebook.title }),
      );
      if (created.payment_url) {
        window.location.assign(created.payment_url);
        return;
      }
      navigate(`/orders/${created.public_id}`, {
        state: {
          order: created,
          buyerEmail: trimmedEmail,
          ebookTitle: ebook.title,
        },
      });
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError(content.genericError);
      }
    } finally {
      setSubmitting(false);
    }
  }

  if (!open) {
    return null;
  }

  const priceLabel = formatPrice(ebook.price);
  const submitLabel = content.submitTemplate.replace("{price}", priceLabel);

  return createPortal(
    <div
      className="checkout-overlay"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) {
          onClose();
        }
      }}
    >
      <div
        className="checkout-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="checkout-title"
        ref={dialogRef}
        onKeyDown={handleKeyDown}
      >
        <button
          type="button"
          className="checkout-close"
          aria-label={content.closeLabel}
          onClick={onClose}
        >
          ×
        </button>
        <h2 className="checkout-title" id="checkout-title">
          {content.title}
        </h2>
        <p className="checkout-description">{content.description}</p>
        <p className="checkout-price">{priceLabel}</p>

        {!paymentsEnabled ? (
          <p className="checkout-alert">{paymentsDisabledLabel}</p>
        ) : null}
        {error ? <p className="checkout-alert">{error}</p> : null}

        <form className="checkout-form" onSubmit={handleSubmit}>
          <div className="checkout-field">
            <label htmlFor="checkout-name">{content.nameLabel}</label>
            <input
              id="checkout-name"
              type="text"
              required
              maxLength={255}
              autoComplete="name"
              ref={nameInputRef}
              value={buyerName}
              onChange={(event) => setBuyerName(event.target.value)}
              placeholder={content.namePlaceholder}
            />
          </div>

          <div className="checkout-field">
            <label htmlFor="checkout-email">{content.emailLabel}</label>
            <input
              id="checkout-email"
              type="email"
              required
              autoComplete="email"
              value={buyerEmail}
              onChange={(event) => setBuyerEmail(event.target.value)}
              placeholder={content.emailPlaceholder}
            />
          </div>

          <div className="checkout-field">
            <label htmlFor="checkout-phone">{content.phoneLabel}</label>
            <input
              id="checkout-phone"
              type="tel"
              required
              inputMode="tel"
              maxLength={24}
              autoComplete="tel"
              value={buyerPhone}
              onChange={(event) => setBuyerPhone(event.target.value)}
              placeholder={content.phonePlaceholder}
            />
          </div>

          <button
            type="submit"
            className="buy-button buy-button-checkout"
            disabled={submitting || !paymentsEnabled}
          >
            <span>{submitting ? content.submittingLabel : submitLabel}</span>
            <span aria-hidden="true" className="buy-button-arrow">
              →
            </span>
          </button>
        </form>

        <p className="checkout-note">{content.secureNote}</p>
      </div>
    </div>,
    document.body,
  );
}
