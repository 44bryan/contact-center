import symbol from "../assets/brand/micei-symbol.png";

/** MICEI Connect AI product brand: the hospital's own emblem plus the product name. */

/**
 * The official Magrabi ICO Cameroon Eye Institute logo has not been supplied yet.
 * Put the approved file in `public/brand/` and set its path here. Until then the institute's name is written out.
 */
export const HOSPITAL_LOGO: string | null = null;
export const HOSPITAL_NAME = "Magrabi ICO Cameroon Eye Institute";

/** The official Magrabi ICO Cameroon Eye Institute emblem, on a white tile so the dark ring stays visible in every theme and in dark mode. */
export const Mark = ({ size = 32 }: { size?: number }) => (
  <span className="mark" style={{ width: size, height: size }} aria-hidden="true"><img src={symbol} alt="" draggable={false} /></span>
);

export const Wordmark = () => <span className="wordmark"><b>MICEI Connect <i>AI</i></b></span>;

export const Institution = () => HOSPITAL_LOGO
  ? <img className="instlogo" src={HOSPITAL_LOGO} alt={HOSPITAL_NAME} />
  : <span className="instname">{HOSPITAL_NAME}</span>;
