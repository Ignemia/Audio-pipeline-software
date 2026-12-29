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
}

export const sharedHttpClient = new HttpClient('');
