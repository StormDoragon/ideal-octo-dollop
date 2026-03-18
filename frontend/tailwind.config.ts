import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{js,ts,jsx,tsx,mdx}", "./components/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        paper: "#f5efe4",
        slate: "#111111",
        rust: "#d45d2b",
        teal: "#1f6f78",
        sky: "#8ecae6",
      },
      boxShadow: {
        card: "0 12px 40px rgba(17, 17, 17, 0.14)",
      },
      keyframes: {
        riseIn: {
          "0%": { opacity: "0", transform: "translateY(18px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
      },
      animation: {
        riseIn: "riseIn 650ms ease forwards",
      },
    },
  },
  plugins: [],
};

export default config;
