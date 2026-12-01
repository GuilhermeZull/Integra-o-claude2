import "./globals.css";

export const metadata = { title: "Higgs Free", description: "Estúdio de imagem e vídeo com IA, local e gratuito" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR">
      <body>{children}</body>
    </html>
  );
}
