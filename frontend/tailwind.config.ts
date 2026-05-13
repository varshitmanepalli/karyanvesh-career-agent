import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx,js,jsx,mdx}"],
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: "#1a6b38",
          50: "#f1faf3",
          100: "#dcf2e2",
          500: "#1a6b38",
          600: "#155a2f",
          700: "#114a26",
        },
        bg: "#f2f4f1",
        surface: "#ffffff",
        primaryBg: "hsl(146, 61%, 96%)",
        foreground: "#181f18",
        muted: "#6e7a6e",
        border: "#cdd4cc",
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"],
      },
      borderRadius: {
        xl: "0.875rem",
        "2xl": "1.25rem",
      },
    },
  },
  plugins: [],
};

export default config;
