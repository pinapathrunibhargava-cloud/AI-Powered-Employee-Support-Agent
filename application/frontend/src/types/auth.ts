export type UserRole = 'employee' | 'hr';

export interface AuthUser {
  id: string;
  employeeCode: string;
  name: string;
  email: string;
  role: UserRole;
  title: string;
  department: string;
}

export interface LoginCredentials {
  email: string;
  password: string;
  rememberMe: boolean;
}

export interface LoginResponse {
  accessToken: string;
  tokenType: string;
  user: AuthUser;
}

export interface AuthSession {
  user: AuthUser;
  accessToken: string;
  isDemoPreview: boolean;
  rememberMe: boolean;
}
