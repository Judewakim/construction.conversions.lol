# Frontend - Next.js Application

A modern React/Next.js frontend for document processing with AWS Cognito authentication.

## Features

- **AWS Cognito Authentication** - Hosted UI integration with JWT token management
- **Document Upload** - Direct S3 upload with presigned URLs
- **Real-time Processing** - Polling-based status updates during document processing
- **Document Review** - Edit extracted data before QuickBooks sync
- **Responsive Design** - Tailwind CSS for mobile-friendly UI

## Environment Setup

Copy `.env.local.example` to `.env.local` and configure:

```bash
cp .env.local.example .env.local
```

### Required Environment Variables

```env
# Backend API
NEXT_PUBLIC_BACKEND_URL=http://localhost:8000

# Cognito Hosted UI Configuration
NEXT_PUBLIC_COGNITO_HOSTED_UI_URL=https://your-domain.auth.us-east-1.amazoncognito.com/login?client_id=YOUR_CLIENT_ID&response_type=token&scope=email+openid+profile&redirect_uri=http://localhost:3000/dashboard
NEXT_PUBLIC_COGNITO_CLIENT_ID=your_cognito_client_id
NEXT_PUBLIC_COGNITO_REDIRECT_URI=http://localhost:3000/dashboard

# File Upload Configuration
NEXT_PUBLIC_ALLOWED_TYPES=application/pdf,text/csv
```

## Cognito Hosted UI Setup

### 1. Configure Cognito User Pool

In AWS Cognito Console:

1. **Create User Pool** with email sign-in
2. **Create App Client** with these settings:
   - Enable "Use Cognito Hosted UI"
   - Add callback URL: `http://localhost:3000/dashboard` (dev) and `https://your-app.vercel.app/dashboard` (prod)
   - Add sign-out URL: `http://localhost:3000/` (dev) and `https://your-app.vercel.app/` (prod)
   - Enable "Implicit grant" flow
   - Select scopes: `email`, `openid`, `profile`

3. **Configure Domain** under "App integration" → "Domain name"

### 2. Build Hosted UI URL

Format: `https://{domain}.auth.{region}.amazoncognito.com/login?client_id={clientId}&response_type=token&scope=email+openid+profile&redirect_uri={redirectUri}`

Example:
```
https://myapp.auth.us-east-1.amazoncognito.com/login?client_id=abc123&response_type=token&scope=email+openid+profile&redirect_uri=http://localhost:3000/dashboard
```

### 3. Token Handling

The app automatically:
1. Redirects to Cognito Hosted UI on sign-in
2. Extracts `id_token` from URL hash after redirect
3. Stores token in `localStorage`
4. Attaches token as `Authorization: Bearer <token>` on API calls
5. Redirects to login if token is missing

## Development

```bash
# Install dependencies
npm install

# Start development server
npm run dev
```

Visit http://localhost:3000

## Application Flow

### 1. Authentication
- User clicks "Sign In" → redirects to Cognito Hosted UI
- After login → redirects to `/dashboard` with token in URL hash
- App extracts and stores token, cleans URL

### 2. Document Upload
- **Idle**: User selects PDF/CSV file
- **Presigning**: Call `POST /uploads/presign` to get S3 upload URL
- **Uploading**: Direct upload to S3 using presigned URL
- **Polling**: Poll `GET /documents/{id}` every 4 seconds
- **Processed**: Show extracted data for review

### 3. Document Review
- Edit vendor, date, total, line items
- Save changes with `PATCH /documents/{id}`
- Approve for QuickBooks with `POST /documents/{id}/approve`

## Pages

- **`/`** - Marketing homepage
- **`/login`** - Cognito Hosted UI redirect
- **`/dashboard`** - Protected upload and review interface

## API Integration

The app uses typed API helpers in `src/lib/api.ts`:

```typescript
// Get presigned upload URL
const response = await api.presignUpload(filename, contentType);

// Upload directly to S3
await uploadToS3(response.uploadUrl, file);

// Poll for processing status
const document = await api.getDocument(documentId);

// Update document
await api.updateDocument(documentId, { vendor: "ACME Corp" });

// Approve for sync
await api.approveDocument(documentId);
```

## State Management

Upload process uses a simple state machine:

```
idle → presigning → uploading → polling → processed/error
```

Each state shows appropriate UI feedback and loading indicators.

## Deployment

### Vercel Deployment

1. Connect GitHub repo to Vercel
2. Set build settings:
   - **Build Command**: `cd apps/frontend && npm run build`
   - **Output Directory**: `apps/frontend/.next`
3. Configure environment variables in Vercel dashboard
4. Update Cognito callback URLs to include production domain

### Environment Variables for Production

```env
NEXT_PUBLIC_BACKEND_URL=https://your-backend.onrender.com
NEXT_PUBLIC_COGNITO_HOSTED_UI_URL=https://your-domain.auth.us-east-1.amazoncognito.com/login?client_id=YOUR_CLIENT_ID&response_type=token&scope=email+openid+profile&redirect_uri=https://your-app.vercel.app/dashboard
NEXT_PUBLIC_COGNITO_REDIRECT_URI=https://your-app.vercel.app/dashboard
```

## Security Notes

- **Token Storage**: Uses localStorage for MVP (consider httpOnly cookies for production)
- **HTTPS Required**: Cognito requires HTTPS for production callbacks
- **Token Validation**: Backend validates all JWT tokens
- **CORS**: Backend configured to allow frontend domain

## Troubleshooting

### Common Issues

1. **"Cognito URL not configured"** - Set `NEXT_PUBLIC_COGNITO_HOSTED_UI_URL`
2. **"Redirect mismatch"** - Ensure callback URL matches Cognito configuration
3. **"API calls fail"** - Check `NEXT_PUBLIC_BACKEND_URL` and CORS settings
4. **"Token not found"** - Clear localStorage and re-authenticate

### Debug Token

Check token in browser console:
```javascript
localStorage.getItem('id_token')
```

Decode JWT at https://jwt.io to verify claims and expiration.