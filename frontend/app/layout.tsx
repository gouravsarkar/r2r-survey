import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Routes to Roots – The Global UK Indian Story | Event Feedback",
  description: "Share your feedback on Routes to Roots – The Global UK Indian Story.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header className="site-header">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/header.png"
            width={738}
            height={172}
            alt="Routes to Roots – a charity event hosted by GMBHCA. An afternoon of inspiring personal journeys, powerful conversations and community celebration, exploring what it means to be British Indian in the UK."
          />
        </header>
        <main className="container">{children}</main>
        <footer className="site-footer">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/footer.png"
            width={744}
            height={181}
            alt="Greater Manchester Bengali Hindu Cultural Association (GMBHCA), Registered Charity No. 1068094."
          />        </footer>
      </body>
    </html>
  );
}
