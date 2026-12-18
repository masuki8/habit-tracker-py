'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';

import Header from '@/components/header';
import { LoadingScreen } from '@/components/ui/loading-screen';
import { useSession } from '@/hooks/use-session';

export default function AuthLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  const router = useRouter();
  const isAuthenticated = useSession();

  useEffect(() => {
    if (isAuthenticated) {
      router.replace('/');
    }
  }, [isAuthenticated, router]);

  if (isAuthenticated !== false) {
    return <LoadingScreen message="認証情報を確認しています..." />;
  }

  return (
    <div className="flex min-h-screen flex-col bg-background">
      <Header />
      <main className="relative flex flex-1 flex-col items-center gap-8 overflow-hidden px-4 py-10 sm:gap-10 sm:py-14">
        <div className="relative text-center">
          <h1 className="brand-mark text-3xl text-ink-brown sm:text-4xl">
            Habit Tracker
          </h1>
        </div>
        {children}
      </main>
    </div>
  );
}
