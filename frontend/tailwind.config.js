/** @type {import('tailwindcss').Config} */
// The design system lives in src/index.css. Tailwind only supplies utilities, mapped to the same tokens.
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  corePlugins: { preflight: false, container: false },
  theme: {
    extend: {
      colors: { ground: "var(--ground)", surface: "var(--surface)", ink: "var(--ink)", line: "var(--line)", staff: "var(--staff)", primary: "var(--primary)", ai: "var(--ai)", wait: "var(--wait)", urgent: "var(--urgent)" },
      fontFamily: { sans: ["Inter Variable", "Inter", "system-ui", "sans-serif"] },
    },
  },
  plugins: [],
};
