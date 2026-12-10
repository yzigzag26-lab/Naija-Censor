import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          950: "#040706",
          900: "#070B09",
          850: "#0A100D",
          800: "#0E1613",
          700: "#14201B",
        },
        line: {
          DEFAULT: "rgba(148, 187, 168, 0.14)",
          strong: "rgba(148, 187, 168, 0.26)",
        },
        naija: {
          50: "#E8FFF4",
          200: "#9CF2C9",
          300: "#5FE3A8",
          400: "#2CCF8C",
          500: "#00A86B",
          600: "#008751",
          700: "#026B42",
          900: "#03341F",
        },
        sand: {
          200: "#F3E3BF",
          300: "#E9CE96",
          400: "#DDB86A",
        },
        danger: "#FF7A6B",
      },
      fontFamily: {
        sans: [
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "Segoe UI",
          "Roboto",
          "Helvetica Neue",
          "Arial",
          "sans-serif",
        ],
        mono: [
          "ui-monospace",
          "SFMono-Regular",
          "SF Mono",
          "JetBrains Mono",
          "Menlo",
          "Consolas",
          "monospace",
        ],
      },
      boxShadow: {
        glow: "0 0 80px -20px rgba(0, 168, 107, 0.55)",
        card: "0 24px 60px -40px rgba(0, 0, 0, 0.9)",
      },
      backgroundImage: {
        "grid-faint":
          "linear-gradient(to right, rgba(148,187,168,0.06) 1px, transparent 1px), linear-gradient(to bottom, rgba(148,187,168,0.06) 1px, transparent 1px)",
      },
      keyframes: {
        "pulse-dot": {
          "0%, 100%": { opacity: "1", transform: "scale(1)" },
          "50%": { opacity: "0.35", transform: "scale(0.82)" },
        },
        "rise-in": {
          from: { opacity: "0", transform: "translateY(14px)" },
          to: { opacity: "1", transform: "translateY(0)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-200% 0" },
          "100%": { backgroundPosition: "200% 0" },
        },
      },
      animation: {
        "pulse-dot": "pulse-dot 2.4s ease-in-out infinite",
        "rise-in": "rise-in 0.6s cubic-bezier(0.16, 1, 0.3, 1) both",
        shimmer: "shimmer 2.8s linear infinite",
      },
    },
  },
  plugins: [],
};

export default config;
