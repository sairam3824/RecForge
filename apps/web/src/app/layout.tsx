import type { Metadata } from "next";
import { Fraunces, Space_Grotesk } from "next/font/google";

import { Providers } from "@/app/providers";
import "@/app/globals.css";

const displayFont = Fraunces({
  subsets: ["latin"],
  variable: "--font-display"
});

const bodyFont = Space_Grotesk({
  subsets: ["latin"],
  variable: "--font-body"
});

export const metadata: Metadata = {
  title: "RecForge",
  description: "Hybrid recommendation platform MVP with collaborative filtering, content retrieval, and LLM reranking."
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className={`${displayFont.variable} ${bodyFont.variable}`}>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}

