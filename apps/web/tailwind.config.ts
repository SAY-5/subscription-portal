import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          900: "#0b0d12",
          700: "#2a2e38",
          500: "#4a4f5b",
          300: "#9ca3af",
        },
        canvas: {
          50: "#fafafa",
          100: "#f4f5f7",
        },
        accent: {
          500: "#2f6feb",
          600: "#2a5fcc",
        },
      },
      screens: {
        sm: "640px",
        md: "768px",
        lg: "1024px",
      },
    },
  },
  plugins: [],
};

export default config;
