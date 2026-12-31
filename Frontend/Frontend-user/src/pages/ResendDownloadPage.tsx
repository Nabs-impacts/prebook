import { ArrowRight } from "lucide-react";
import { useState, type FormEvent } from "react";
import { ApiError } from "../api/client";
import { resendDownloadLink } from "../api/endpoints";
import { EmailInput } from "../components/EmailInput";

export function ResendDownloadPage() {
  const [orderPublicId, setOrderPublicId] = useState("");
  const [email, setEmail] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setMessage(null);
    setSubmitting(true);

    try {
      const res = await resendDownloadLink({
        order_public_id: orderPublicId.trim(),
        email: email.trim(),
      });
      setMessage(res.message);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Impossible de traiter votre demande pour le moment.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="card">
      <h1 className="title-xl">Retrouver mon lien</h1>
      <p className="summary">
        Entre ton identifiant de commande et ton email d’achat pour recevoir un
        nouveau lien de téléchargement.
      </p>

      {error && <div className="alert alert-error">{error}</div>}
      {message && <div className="alert alert-success">{message}</div>}

      <form onSubmit={handleSubmit}>
        <div className="field">
          <label htmlFor="order-id">Identifiant de commande</label>
          <input
            id="order-id"
            className="input"
            type="text"
            required
            value={orderPublicId}
            onChange={(e) => setOrderPublicId(e.target.value)}
            placeholder="00000000-0000-0000-0000-000000000000"
          />
        </div>

        <div className="field">
          <label htmlFor="buyer-email">Email d’achat</label>
          <EmailInput
            id="buyer-email"
            className="input"
            required
            value={email}
            onValueChange={setEmail}
            placeholder="toi@exemple.com"
          />
        </div>

        <button type="submit" className="btn btn-primary" disabled={submitting}>
          {submitting ? "Envoi..." : "Recevoir mon lien"}
          {!submitting ? <ArrowRight size={16} aria-hidden="true" /> : null}
        </button>
      </form>
    </section>
  );
}
