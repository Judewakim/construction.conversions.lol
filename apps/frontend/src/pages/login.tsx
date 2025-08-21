import Head from 'next/head';

export default function Login() {
  const cognitoHostedUIUrl = process.env.NEXT_PUBLIC_COGNITO_HOSTED_UI_URL;

  return (
    <>
      <Head>
        <title>Sign In - Construction Conversions</title>
      </Head>
      
      <div className="min-h-screen flex items-center justify-center bg-gray-50 py-12 px-4 sm:px-6 lg:px-8">
        <div className="max-w-md w-full space-y-8">
          <div>
            <h2 className="mt-6 text-center text-3xl font-extrabold text-gray-900">
              Sign in to your account
            </h2>
            <p className="mt-2 text-center text-sm text-gray-600">
              Access your document processing dashboard
            </p>
          </div>
          
          <div className="mt-8 space-y-6">
            <div className="rounded-md shadow-sm">
              {cognitoHostedUIUrl ? (
                <a
                  href={cognitoHostedUIUrl}
                  className="group relative w-full flex justify-center py-3 px-4 border border-transparent text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
                >
                  Sign in with AWS Cognito
                </a>
              ) : (
                <div className="bg-red-50 border border-red-200 rounded-md p-4">
                  <p className="text-sm text-red-600">
                    Cognito Hosted UI URL not configured. Please set NEXT_PUBLIC_COGNITO_HOSTED_UI_URL in your environment variables.
                  </p>
                </div>
              )}
            </div>
            
            <div className="text-center">
              <p className="text-xs text-gray-500">
                You will be redirected to AWS Cognito for secure authentication
              </p>
            </div>
          </div>
        </div>
      </div>
    </>
  );
}