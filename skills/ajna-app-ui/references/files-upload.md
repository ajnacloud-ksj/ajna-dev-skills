# Upload and show a file

The two backend routes come from the SDK. You call them from the page with the `api` client.

## Who can upload

- `POST /v1/storage/upload-url` needs `data.write`. A person without it (for example a
  `viewer`) gets 403 `forbidden`. The template's `CAPABILITY` has no `data.write` entry: add
  `dataWrite: "data.write"` to `src/features/auth/capabilities.ts`, hide the upload control with
  `can(CAPABILITY.dataWrite)`, and handle the 403.
- `POST /v1/storage/download-url` needs `scope.read`.
- The SDK route accepts any `content_type`. Check the type and the size of the file in the page
  before the upload, and check them again in the backend where your row takes the `file_key`.

## Upload

```ts
// src/features/files/api.ts
import { api } from "@/lib/api"

interface IUploadUrl {
  upload_url: string
  file_key: string
  expires_in: number
  headers: Record<string, string>
}

const ALLOWED_TYPES = ["image/jpeg", "image/png", "image/webp"]
const MAX_BYTES = 10 * 1024 * 1024

/** Upload one file. Returns the file_key to save in your row. */
export async function uploadPhoto(file: File, folder = "photos"): Promise<string> {
  if (!ALLOWED_TYPES.includes(file.type)) {
    throw new Error("Choose a JPEG, PNG or WebP image.")
  }
  if (file.size > MAX_BYTES) {
    throw new Error("The image must be 10 MB or smaller.")
  }
  const { data } = await api.post<IUploadUrl>("/storage/upload-url", {
    filename: file.name,
    content_type: file.type,
    folder,
  })
  // Plain fetch, NOT the api client: use the address exactly as the answer gives it. Deployed,
  // it is a storage address (no cookies go there). On your computer it is a path on the app's
  // own API, and the same-origin fetch sends the session cookie that it needs.
  const put = await fetch(data.upload_url, {
    method: "PUT",
    headers: { "Content-Type": file.type, ...data.headers },
    body: file,
  })
  if (!put.ok) {
    throw new Error("The file could not be uploaded. Try again.")
  }
  return data.file_key
}
```

- Send the `headers` of the answer on the PUT. They can be empty. Some storage needs them.
- The upload address expires (default 300 seconds). Ask for it just before the upload, not when
  the page opens.
- Save `file_key` in your row (through your own backend route). Never save an address.

### On your computer (ibex)

With base image `py312-8.13.0` or later, the upload works the same in the ibex dev loop
(`http://<org>.<app>.localhost:<port>`). The SDK changes only the answer: `upload_url` is a path
on the app's own API (`/api/v1/storage/dev-upload?t=...`), `headers` is empty, and the backend
sends the file on. The limit there is 50 MB. The code above does not change.

A CORS error on the upload from `<org>.<app>.localhost` means an older base image. The app
cannot fix it: move the base image to `py312-8.13.0` or later (the `ajna-start-here` skill says
how to find the newest one). Do not add a proxy, do not ask for a storage CORS rule, and never
put a storage address or bucket name in the UI or its configuration.

## Show the file

```ts
export async function fileUrl(fileKey: string, variant?: "thumb" | "medium" | "original") {
  const { data } = await api.post<{ download_url: string }>("/storage/download-url", {
    file_key: fileKey,
    ...(variant ? { variant } : {}),
  })
  return data.download_url
}
```

- The download address expires (default 3600 seconds). Keep it in the query cache for less than
  that time, and ask again when an image fails to load.
- A `file_key` of another organisation gets 403.
- The page's Content Security Policy must allow the storage address that the SDK returns
  (`img-src` for images, `connect-src` for the PUT). Ask the maintainers for the value of your
  deployment. Do not write a host name into the code.
