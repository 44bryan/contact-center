/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: { 50: "#f2f6fb", 100: "#e1eaf5", 600: "#1d4f8c", 700: "#173f70", 800: "#122f54", 900: "#0c2038", 950: "#081526" },
        accent: { 50: "#effaf8", 100: "#d5f2ed", 500: "#12998a", 600: "#0c7d71", 700: "#0a645b" },
      },
      fontFamily: { sans: ["Inter", "system-ui", "Segoe UI", "Roboto", "Helvetica Neue", "Arial", "sans-serif"] },
    },
  },
  plugins: [],
};
