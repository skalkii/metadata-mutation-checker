/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: [
          "Inter",
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "Segoe UI",
          "sans-serif",
        ],
        serif: [
          '"Source Serif 4"',
          '"Source Serif Pro"',
          "ui-serif",
          "Georgia",
          "serif",
        ],
        mono: [
          '"JetBrains Mono"',
          "ui-monospace",
          "SFMono-Regular",
          "Menlo",
          "monospace",
        ],
      },
      colors: {
        // Claude-style warm neutrals
        canvas: {
          DEFAULT: "#FAF9F5",
          subtle: "#F5F2E9",
          card: "#FFFFFF",
        },
        ink: {
          DEFAULT: "#1F1E1A",
          soft: "#3D3A33",
          muted: "#6B6760",
          faint: "#A8A29A",
        },
        rule: "#E8E4D8",
        // Coral primary (Claude orange family)
        coral: {
          50: "#FBF1ED",
          100: "#F5DDD0",
          200: "#ECBCA4",
          300: "#E29A77",
          400: "#D97757",
          500: "#C96442",
          600: "#A84F31",
          700: "#7E3A24",
        },
        // Semantic for risk badges — warm-tuned to match palette
        sage: {
          50: "#EEF3EB",
          100: "#DDE7D6",
          800: "#3F5C32",
        },
        ochre: {
          50: "#FAF1DE",
          100: "#F2DFB6",
          800: "#7A4F0E",
        },
        terracotta: {
          50: "#F8E5DD",
          100: "#F0C7B9",
          800: "#7C2D14",
        },
      },
      boxShadow: {
        card: "0 1px 2px rgba(31, 30, 26, 0.04), 0 8px 24px rgba(31, 30, 26, 0.04)",
        soft: "0 1px 2px rgba(31, 30, 26, 0.05)",
      },
      borderRadius: {
        xl: "0.875rem",
        "2xl": "1.125rem",
      },
    },
  },
  plugins: [],
};
