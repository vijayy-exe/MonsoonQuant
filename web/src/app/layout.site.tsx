import type { Metadata } from "next";
import { Anek_Latin, Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

// Anek is Ek Type's family for India's scripts, drawn in Mumbai.
const anek = Anek_Latin({ variable: "--font-anek", subsets: ["latin"], axes: ["wdth"] });
const geistSans = Geist({ variable: "--font-geist-sans", subsets: ["latin"] });
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });

const url = process.env.MQ_SITE_URL ?? "http://localhost:3000/";
const description =
  "In 2026 India began trading rain. MonsoonQuant prices the Mumbai and Chennai rainfall futures, " +
  "simulates 10,000 monsoons in your browser, and shows what a hedge would have done in 75 real seasons.";

export const metadata: Metadata = {
  metadataBase: new URL(url),
  title: "MonsoonQuant: what is a monsoon worth?",
  description,
  openGraph: {
    title: "What is a monsoon worth?",
    description,
    url,
    siteName: "MonsoonQuant",
    type: "website",
    images: [{ url: new URL("og.png", url), width: 1200, height: 630, alt: "MonsoonQuant" }],
  },
  twitter: { card: "summary_large_image", images: [new URL("og.png", url)] },
};

const THEME_INIT_SCRIPT = `
(function () {
  try {
    var stored = localStorage.getItem("mq-theme");
    var theme = stored || (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    document.documentElement.setAttribute("data-theme", theme);
  } catch (e) {}
})();
`;

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html
      lang="en"
      className={`${anek.variable} ${geistSans.variable} ${geistMono.variable} h-full antialiased`}
      suppressHydrationWarning
    >
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT_SCRIPT }} />
      </head>
      <body className="min-h-full bg-background text-foreground">{children}</body>
    </html>
  );
}
