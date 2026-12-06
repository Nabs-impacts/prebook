interface ValueTagProps {
  value: string;
}

export function ValueTag({ value }: ValueTagProps) {
  return (
    <span className="value-tag">
      <span className="value-tag-label">VALEUR</span>
      <span className="value-tag-amount">{value}</span>
    </span>
  );
}
