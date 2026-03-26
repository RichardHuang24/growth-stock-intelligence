import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        background: "#0A0A0B",
        card: "#111114",
        border: "#1E1E24",
        accent: {
          blue: "#3B82F6",
          green: "#22C55E",
          red: "#EF4444",
        },
        text: {
          primary: "#F1F5F9",
          secondary: "#94A3B8",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
      },
      borderRadius: {
        card: "6px",
        button: "4px",
      },
    },
  },
  plugins: [],
};

export default config;
