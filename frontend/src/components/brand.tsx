/** MICEI Connect AI product brand (Logo B: the Landolt C used to test sight, with a message arriving in its gap). */

/**
 * The official Magrabi ICO Cameroon Eye Institute logo has not been supplied yet.
 * Put the approved file in `public/brand/` and set its path here. Until then the institute's name is written out.
 */
export const HOSPITAL_LOGO: string | null = null;
export const HOSPITAL_NAME = "Magrabi ICO Cameroon Eye Institute";

/** The symbol. It takes the current text colour; the dot takes the theme's node colour. */
export const Mark = ({ size = 32 }: { size?: number }) => (
  <svg className="mark" width={size} height={size} viewBox="0 0 48 48" aria-hidden="true">
    <path fill="currentColor" d="M43.4 19.2A20 20 0 1 0 43.4 28.8H31.3A8.6 8.6 0 1 1 31.3 19.2Z" />
    <circle cx="39.5" cy="24" r="4.8" fill="var(--mark-node)" />
  </svg>
);

export const Wordmark = () => <span className="wordmark"><b>MICEI Connect <i>AI</i></b></span>;

export const Institution = () => HOSPITAL_LOGO
  ? <img className="instlogo" src={HOSPITAL_LOGO} alt={HOSPITAL_NAME} />
  : <span className="instname">{HOSPITAL_NAME}</span>;
