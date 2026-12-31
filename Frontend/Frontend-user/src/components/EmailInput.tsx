import { useState, type InputHTMLAttributes } from "react";
import { suggestEmailCorrection } from "../lib/emailSuggestion";

interface EmailInputProps
  extends Omit<
    InputHTMLAttributes<HTMLInputElement>,
    "type" | "value" | "onChange"
  > {
  value: string;
  onValueChange: (value: string) => void;
}

export function EmailInput({
  value,
  onValueChange,
  onBlur,
  ...rest
}: EmailInputProps) {
  const [suggestion, setSuggestion] = useState<string | null>(null);

  return (
    <span className="email-input-wrap" aria-live="polite">
      <input
        type="email"
        {...rest}
        value={value}
        onChange={(event) => {
          onValueChange(event.target.value);
          setSuggestion(null);
        }}
        onBlur={(event) => {
          onBlur?.(event);
          setSuggestion(suggestEmailCorrection(event.currentTarget.value));
        }}
      />
      {suggestion ? (
        <button
          type="button"
          className="email-suggestion"
          onClick={() => {
            onValueChange(suggestion);
            setSuggestion(null);
          }}
        >
          Tu voulais dire {suggestion} ?
        </button>
      ) : null}
    </span>
  );
}
