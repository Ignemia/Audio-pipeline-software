import axios, { AxiosInstance } from 'axios';
import type { ApiEnvelope } from '../types/common';

/** Reads from the server of the page; used where a failed request may simply throw. */
export class HttpClient {
  private readonly client: AxiosInstance;

  /** A client for one server address; empty means the page's own. */
  constructor(baseURL = '') {
    this.client = axios.create({
      baseURL,
      timeout: 10000,
      headers: {
        'Content-Type': 'application/json',
      },
    });
  }

  /** The body of a GET; rejects on a failed request. */
  public async get<T = ApiEnvelope>(url: string): Promise<T> {
    const resp = await this.client.get<T>(url);
    return resp.data;
  }
}

/** The one client for the page's own server. */
export const sharedHttpClient = new HttpClient('');
