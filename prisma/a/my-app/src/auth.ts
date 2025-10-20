import NextAuth from "next-auth";
export const{handlers, signIn, signOut, auth} = NextAuth({
  providers: [
    // Add your authentication providers here
  ],
  secret: process.env.AUTH_SECRET,
});