'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { FormEvent, useState } from 'react';

import { Button } from '@/components/ui/button';
import { FormCard } from '@/components/ui/form-card';
import { ErrorMessage } from '@/components/ui/error-message';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { ApiError, apiFetch } from '@/lib/api';
import { saveSession } from '@/lib/auth-session';
import { clearLoginUsername, getLoginUsername } from '@/lib/login-username';
import type { LoginResponse } from '@/types/api';

export default function Login() {
  const router = useRouter();
  const [username, setUsername] = useState(getLoginUsername);
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError('');
    setIsSubmitting(true);

    try {
      const response = await apiFetch<LoginResponse>('/login/', {
        method: 'POST',
        credentials: 'omit',
        body: JSON.stringify({
          username: username.trim(),
          password,
        }),
      });

      saveSession(response.token);
      router.replace('/');
    } catch (requestError) {
      const message = requestError instanceof Error ? requestError.message : '';
      setError(
        requestError instanceof ApiError && [400, 401].includes(requestError.status)
          ? 'ユーザー名またはパスワードが正しくありません。'
          : message || 'ログインできませんでした。もう一度お試しください。',
      );
    } finally {
      setIsSubmitting(false);
      clearLoginUsername();
    }
  }

  return (
    <div className="relative w-full max-w-lg">
      <FormCard className="w-full">
        <div className="mx-auto w-full max-w-sm">
          <div className="mb-8 text-center">
            <h2>ログイン</h2>
            <hr className="title-border" />
          </div>

          <form className="space-y-5" onSubmit={handleSubmit}>
            <div>
              <Label htmlFor="username">ユーザー名（アカウントID）</Label>
              <Input
                id="username"
                name="username"
                autoComplete="username"
                autoCapitalize="none"
                spellCheck={false}
                required
                autoFocus
                value={username}
                onChange={(event) => setUsername(event.target.value)}
              />
            </div>

            <div>
              <Label htmlFor="password">パスワード</Label>
              <Input
                id="password"
                name="password"
                type="password"
                autoComplete="current-password"
                placeholder="パスワードを入力"
                required
                value={password}
                onChange={(event) => setPassword(event.target.value)}
              />
            </div>

            {error && <ErrorMessage>{error}</ErrorMessage>}

            <Button
              className="mt-8 w-full"
              type="submit"
              isLoading={isSubmitting}
              loadingLabel="ログイン中"
            >
              ログイン
            </Button>
          </form>
        </div>
      </FormCard>
      <p className="my-6 text-center text-sm text-gray-600">
        アカウントをお持ちでないですか？
        <Link
          className="font-bold text-primary hover:text-primary-hover hover:underline"
          href="/signup"
        >
          新規登録
        </Link>
      </p>
    </div>
  );
}
