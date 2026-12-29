import axios, { AxiosInstance } from 'axios';

/** Reads from the server of the page; used where a failed request may simply throw. */
export class HttpClient {
  private readonly client: AxiosInstance;

  /** A client for the page's own server. */
  constructor() {
    this.client = axios.create({
      timeout: 10000,
      headers: {
        'Content-Type': 'application/json',
      },
    });
  }

  /** The body of a GET; rejects on a failed request. */
  public async get<T>(url: string): Promise<T> {
    const resp = await this.client.get<T>(url);
    return resp.data;
  }
}

/** The one client for the page's own server. */
export const sharedHttpClient = new HttpClient();
