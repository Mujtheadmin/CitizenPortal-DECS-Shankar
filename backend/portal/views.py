import hashlib
import time
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView


# ── Signup ────────────────────────────────────────────────────────────────────

class SignupView(APIView):
    """
    POST /api/v1/auth/signup/
    Creates a new User record and returns a DRF auth token.
    Token is written to the auth_token table (relational DB).
    """
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username', '').strip()
        email    = request.data.get('email', '').strip()
        password = request.data.get('password', '')

        if not username or not password:
            return Response(
                {'detail': 'username and password are required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if User.objects.filter(username=username).exists():
            return Response(
                {'username': ['A user with that username already exists.']},
                status=status.HTTP_400_BAD_REQUEST
            )

        user = User.objects.create_user(
            username=username, email=email, password=password
        )
        token, _ = Token.objects.get_or_create(user=user)

        return Response(
            {'token': token.key, 'username': user.username, 'id': user.id},
            status=status.HTTP_201_CREATED
        )


# ── Login ─────────────────────────────────────────────────────────────────────

class LoginView(APIView):
    """
    POST /api/v1/auth/login/
    Authenticates credentials against the DB; returns or creates an auth token.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username', '')
        password = request.data.get('password', '')

        user = authenticate(request, username=username, password=password)
        if not user:
            return Response(
                {'detail': 'Invalid username or password.'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        token, _ = Token.objects.get_or_create(user=user)
        return Response({'token': token.key, 'username': user.username})


# ── Logout ────────────────────────────────────────────────────────────────────

class LogoutView(APIView):
    """
    POST /api/v1/auth/logout/
    Deletes the token from the database, invalidating the session immediately.
    Requires: Authorization: Token <token>
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        request.user.auth_token.delete()
        return Response({'detail': 'Successfully logged out.'})


# ── Health ────────────────────────────────────────────────────────────────────

class HealthView(APIView):
    """
    GET /api/v1/health/
    Kubernetes readinessProbe target.  Returns 200 only when the app can
    reach the database (a failed DB query means the pod is not ready to
    serve traffic and will be removed from the Service endpoint list).
    """
    permission_classes = [AllowAny]

    def get(self, request):
        try:
            # Lightweight DB connectivity check – no table scan
            from django.db import connection
            connection.ensure_connection()
            db_ok = True
        except Exception:
            db_ok = False

        if db_ok:
            return Response({'status': 'ok', 'db': 'connected'})

        return Response(
            {'status': 'degraded', 'db': 'unreachable'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )


# ── CPU-Intensive Compute (HPA demo) ─────────────────────────────────────────

class ComputeView(APIView):
    """
    POST /api/v1/compute/
    Performs a deliberately CPU-intensive loop to spike container CPU usage to
    ~90%, demonstrating Kubernetes HPA scale-out behaviour.

    Body (optional):
        { "iterations": 5000000 }  – default 5 million

    The workload repeatedly SHA-256 hashes a counter string; this is
    purely for demonstration and has no security or real-world purpose.

    AUTH: optional – accepts both anonymous and authenticated requests so the
    "Simulate High Traffic" button works without requiring login.
    """
    permission_classes = [AllowAny]
    MAX_ITERATIONS = 20_000_000  # safety cap to prevent runaway goroutine

    def post(self, request):
        iterations = int(request.data.get('iterations', 5_000_000))
        iterations = min(iterations, self.MAX_ITERATIONS)

        start = time.perf_counter()
        h = hashlib.sha256()
        # CPU-bound loop: each iteration feeds the running hash with a counter
        # This avoids JIT short-circuits and keeps the GIL busy.
        for i in range(iterations):
            h.update(str(i).encode())

        elapsed  = time.perf_counter() - start
        result   = h.hexdigest()

        return Response({
            'iterations': iterations,
            'elapsed_seconds': round(elapsed, 4),
            'result': result[:16],   # first 16 hex chars of final hash
        })
