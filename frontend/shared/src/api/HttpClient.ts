import axios, { AxiosInstance } from 'axios';
import type { ApiEnvelope } from '../types/common';

export class HttpClient {
  private readonly client: AxiosInstance;

  constructor(baseURL = '') {
    this.client = axios.create({
      baseURL,
      timeout: 10000,
      headers: {
        'Content-Type': 'application/json',
      },
    });
  }

  public async get<T = ApiEnvelope>(url: string): Promise<T> {
    const resp = await this.client.get<T>(url);
    return resp.data;
  }

  public async post<T = ApiEnvelope>(url: string, body?: unknown): Promise<T> {
    const resp = await this.client.post<T>(url, body ?? {});
    return resp.data;
  }

  public async put<T = ApiEnvelope>(url: string, body?: unknown): Promise<T> {
    const resp = await this.client.put<T>(url, body ?? {});
    return resp.data;
  }

  public async del<T = ApiEnvelope>(url: string): Promise<T> {
    const resp = await this.client.delete<T>(url);
    return resp.data;
  }

  public async getBlob(url: string): Promise<Blob> {
    const resp = await this.client.get<Blob>(url, { responseType: 'blob' });
    return resp.data;
  }
}

export const sharedHttpClient = new HttpClient('');
