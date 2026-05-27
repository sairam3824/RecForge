import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/lib/**/*.{js,ts,jsx,tsx,mdx}"
  ],
  theme: {
    extend: {
      colors: {
        ink: "#132238",
        sand: "#f7f1e6",
        ember: "#d97745",
        surf: "#4c8da8",
        pine: "#5f7d66"
      },
      boxShadow: {
        card: "0 20px 60px rgba(19, 34, 56, 0.12)"
      },
      fontFamily: {
        display: ["var(--font-display)"],
        body: ["var(--font-body)"]
      },
      backgroundImage: {
        hero: "radial-gradient(circle at top left, rgba(217, 119, 69, 0.22), transparent 30%), radial-gradient(circle at top right, rgba(76, 141, 168, 0.18), transparent 24%), linear-gradient(180deg, #f7f1e6 0%, #fffaf2 58%, #fff 100%)"
      }
    }
  },
  plugins: []
};

export default config;

