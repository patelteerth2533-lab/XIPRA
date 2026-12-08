/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#070f21",
          900: "#0c1836",
          800: "#142652",
          700: "#1d356e",
        },
        electric: {
          500: "#2563eb",
          600: "#1d4ed8",
          400: "#3b82f6",
        },
      },
    },
  },
  plugins: [],
};
