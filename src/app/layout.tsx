import type { Metadata } from "next";
import { Doto, Geist, Geist_Mono } from "next/font/google";
import "./globals.css";
import { ThemeProvider } from "@/components/theme-provider";
import SkullKnightPet from "@/components/SkullKnightPet";
import { Analytics } from '@vercel/analytics/next';
import { SpeedInsights } from '@vercel/speed-insights/next';

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

const doto = Doto({
  variable: "--font-doto",
  subsets: ["latin"],
  weight: ["400", "700", "900"],
  display: "swap",
});

export const metadata: Metadata = {
  metadataBase: new URL(
    process.env.NEXT_PUBLIC_SITE_URL || "https://ashutoshx7.me"
  ),
  title: "Ashutoshx11",
  description:
    "Full stack developer building clean, modern websites and apps with a focus on design, functionality, and attention to detail.",
  icons: {
    icon: [
      { url: "/favicon.ico", sizes: "any" },
      { url: "/icon.png", type: "image/png", sizes: "256x256" },
    ],
    apple: [{ url: "/apple-icon.png", type: "image/png", sizes: "180x180" }],
  },
  openGraph: {
    title: "Ashutoshx11",
    description:
      "Full stack developer building clean, modern websites and apps.",
    url: "https://ashutoshx7.me",
    siteName: "Ashutoshx11",
    type: "website",
    images: [
      {
        url: "https://ashutoshx7.me/og-image.jpg",
        secureUrl: "https://ashutoshx7.me/og-image.jpg",
        width: 1024,
        height: 576,
        type: "image/jpeg",
        alt: "Ashutoshx11 - Engineer / Artist Portfolio",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "Ashutoshx11",
    description:
      "Full stack developer building clean, modern websites and apps.",
    site: "@Ashutoshx11",
    creator: "@Ashutoshx11",
    images: ["https://ashutoshx7.me/og-image.jpg"],
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      suppressHydrationWarning
      className={`${geistSans.variable} ${geistMono.variable} ${doto.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col dark:bg-black dark:text-zinc-50 transition-colors duration-300">
        <ThemeProvider
          attribute="class"
          defaultTheme="system"
          enableSystem
          disableTransitionOnChange
        >
          {children}
          <SkullKnightPet />
        </ThemeProvider>
        <Analytics />
        <SpeedInsights />
      </body>
    </html>
  );
}
