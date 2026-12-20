/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#F5EEDB",
        card: "#FFFAF0",
        paper: "#FFFBF0",
        line: "#E2DCC9",
        ink: "#2B2A23",
        muted: "#706B5C",
        brand: {
          DEFAULT: "#6F7F4D",
          dark: "#55623B",
          soft: "#EDEFDD",
          50: "#F2F3E6",
          100: "#E5E7D3",
          200: "#D2D6B8",
          300: "#B7BE95",
          400: "#929C70",
          500: "#6F7F4D",
          600: "#5C6A40",
          700: "#4A5634",
          800: "#3A4429",
          900: "#2C331F",
        },
        accent: "#B85C3E",
        gold: "#C19A3F",
        warn: "#B07A33",
        danger: "#B4472F",
      },
      borderRadius: {
        card: "24px",
      },
      boxShadow: {
        card: "0 1px 0 rgba(43,42,35,.04)",
        paper: "0 1px 2px rgba(43,42,35,.05), 0 16px 40px -32px rgba(43,42,35,.45)",
        lift: "0 22px 48px -28px rgba(43,42,35,.4)",
      },
      fontFamily: {
        sans: [
          "Inter",
          "PingFang SC",
          "Microsoft YaHei",
          "Noto Sans SC",
          "system-ui",
          "sans-serif",
        ],
        serif: [
          "Songti SC",
          "Noto Serif SC",
          "Source Han Serif SC",
          "STZhongsong",
          "SimSun",
          "STSong",
          "serif",
        ],
      },
    },
  },
  plugins: [],
};
