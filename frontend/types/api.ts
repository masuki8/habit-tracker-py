export type Page<T> = {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export type HabitResponse = {
  id: number;
  user: number;
  title: string;
  description: string | null;
  icon: string;
  recordsCount: number;
  created: string;
  updated: string;
};

export type HabitWithRecordsResponse = HabitResponse & {
  records: DailyRecordResponse[];
};

export type RecordResponse = {
  id: number;
  habit: number;
  content: string | null;
  recorded: string;
  level: number | null;
};

export type DailyRecordResponse = {
  recorded: string;
  level: number;
};

export type MonthlyRecordsResponse = {
  month: string;
  records: DailyRecordResponse[];
};

export type TemplateResponse = {
  id: number;
  habit: number;
  content: string;
  created: string;
  updated: string;
};

export type UserResponse = {
  id: number;
  accountId: string;
  name: string;
  email: string;
};

export type LoginResponse = {
  token: string;
};

export type AccountIdAvailabilityResponse = {
  available: boolean;
};
