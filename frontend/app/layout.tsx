import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "ClaimLens AI",
  description: "Evidence-backed claim analysis for human reviewers",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}

