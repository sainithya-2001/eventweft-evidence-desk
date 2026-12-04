// The host resolves these modules at runtime (import map). Only the parts this page uses are declared.
declare module '@kirocrew/app-sdk' {
  export interface AppApiClient {
    get<T = any>(path: string): Promise<T>
    post<T = any>(path: string, body?: unknown): Promise<T>
    put<T = any>(path: string, body?: unknown): Promise<T>
    patch<T = any>(path: string, body?: unknown): Promise<T>
    del<T = any>(path: string, body?: unknown): Promise<T>
  }
  export function useAppApi(): AppApiClient
  export function useNotify(): (text: string, opts?: Record<string, unknown>) => void
}

declare module '@kirocrew/app-sdk/ui' {
  import type { ComponentType, ReactNode } from 'react'
  export const Card: ComponentType<{ children?: ReactNode; className?: string }>
  export const CardTitle: ComponentType<{ children?: ReactNode }>
  export const Btn: ComponentType<any>
  export const Badge: ComponentType<any>
  export const PageHeader: ComponentType<{ title: string; subtitle?: string; children?: ReactNode }>
  export const EmptyState: ComponentType<any>
  export const StatCard: ComponentType<any>
}
