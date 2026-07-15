import type { Metadata } from "next";
import Link from "next/link";
import Nav from "./components/Nav";
import "./globals.css";

export const metadata: Metadata = {
  title: "SamDocs — Chat with your documents",
  description:
    "SamDocs by Sameer Ahmed — a RAG-as-a-Service app. Upload documents, then chat with answers grounded in them and shown with citations.",
  icons: {
    icon: "/logo.svg",
    shortcut: "/logo.svg",
    apple: "/logo.svg",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        <header className="site-header">
          <Link href="/" className="brand" aria-label="SamDocs home">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/logo.svg" alt="SamDocs SA monogram logo" />
            <span>
              <span className="wordmark">
                Sam<span className="doc">Docs</span>
              </span>
              <span className="tag">RAG-as-a-Service</span>
            </span>
          </Link>
          <Nav />
        </header>

        <main className="main">{children}</main>

        <footer className="site-footer">
          <span>Built by Sameer Ahmed</span>
          <span className="links">
            <a
              href="https://github.com/SameerAhm-ed"
              target="_blank"
              rel="noreferrer noopener"
            >
              GitHub
            </a>
            <a
              href="https://www.linkedin.com/in/sameerahm-ed/"
              target="_blank"
              rel="noreferrer noopener"
            >
              LinkedIn
            </a>
          </span>
        </footer>
      </body>
    </html>
  );
}
