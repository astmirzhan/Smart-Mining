/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        page: "#D5D6DD",
        frame: "#EDEEF1",
        ink: "#15171C",
        muted: "#8B8F9A",
        line: "#ECEDF1",
        violet: { DEFAULT: "#A285F4", deep: "#7B5BE4", soft: "#EEE8FD" },
        lime: { DEFAULT: "#C4EBB5", deep: "#3F7A31" },
        amber: { DEFAULT: "#F5C163", soft: "#FCF0D8" },
      },
      fontFamily: {
        sans: ['"SF Pro Display"', '-apple-system', 'BlinkMacSystemFont', 'Inter', '"Segoe UI"', 'Roboto', 'sans-serif'],
      },
      borderRadius: { card: "22px" },
      boxShadow: {
        card: "0 1px 2px rgba(21,23,28,.03), 0 10px 30px -18px rgba(21,23,28,.18)",
        lift: "0 18px 40px -22px rgba(21,23,28,.35)",
      },
    },
  },
  plugins: [],
};
