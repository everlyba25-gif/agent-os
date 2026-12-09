import type { Metadata } from "next";
import "./globals.css";
import "@/components/spaces/spaces.css";
import { AppModalProvider } from "@/components/AppModalProvider";

const geistSans = { variable: "var(--font-geist-sans)" };
const geistMono = { variable: "var(--font-geist-mono)" };

export const metadata: Metadata = {
  title: "Agent OS - Autonomous Multi-Agent AI Company",
  description: "Operating system for autonomous multi-agent AI workforce with realtime Kanban, DAG workflows, and code execution.",
  manifest: "/manifest.json",
  themeColor: "#0969da",
  icons: {
    icon: "/icon.svg",
    apple: "/icon.png"
  }
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${geistSans.variable} ${geistMono.variable}`}>
      <body style={{ display: 'flex', flexDirection: 'column', minHeight: '100vh', margin: 0 }}>
        <AppModalProvider>
          <div style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
            {children}
          </div>
        </AppModalProvider>
      </body>
    </html>
  );
}
