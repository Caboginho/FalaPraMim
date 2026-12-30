import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:google_sign_in/google_sign_in.dart';

import 'google_sign_in_web_button_stub.dart'
    if (dart.library.js_interop) 'google_sign_in_web_button_web.dart'
    as web_button;

typedef GoogleIdTokenCallback = Future<void> Function(String idToken);

class GoogleIdentityButton extends StatefulWidget {
  const GoogleIdentityButton({
    required this.label,
    required this.onIdToken,
    this.enabled = true,
    super.key,
  });

  final String label;
  final GoogleIdTokenCallback onIdToken;
  final bool enabled;

  @override
  State<GoogleIdentityButton> createState() => _GoogleIdentityButtonState();
}

class _GoogleIdentityButtonState extends State<GoogleIdentityButton> {
  static final GoogleSignIn _googleSignIn = GoogleSignIn.instance;
  static Future<void>? _initialization;

  static const _webClientId = String.fromEnvironment('GOOGLE_WEB_CLIENT_ID');
  static const _serverClientId = String.fromEnvironment(
    'GOOGLE_SERVER_CLIENT_ID',
  );
  static const _iosClientId = String.fromEnvironment('GOOGLE_IOS_CLIENT_ID');

  StreamSubscription<GoogleSignInAuthenticationEvent>? _webEvents;
  bool _ready = false;
  bool _busy = false;
  String? _error;

  bool get _isSupportedPlatform =>
      kIsWeb ||
      defaultTargetPlatform == TargetPlatform.android ||
      defaultTargetPlatform == TargetPlatform.iOS;

  bool get _hasClientId => kIsWeb
      ? _webClientId.isNotEmpty
      : defaultTargetPlatform == TargetPlatform.android
      ? _serverClientId.isNotEmpty
      : defaultTargetPlatform == TargetPlatform.iOS &&
            _iosClientId.isNotEmpty &&
            _serverClientId.isNotEmpty;

  @override
  void initState() {
    super.initState();
    if (_isSupportedPlatform && _hasClientId) {
      unawaited(_initialize());
    }
  }

  Future<void> _initialize() async {
    try {
      _initialization ??= _googleSignIn.initialize(
        clientId: kIsWeb
            ? _webClientId
            : defaultTargetPlatform == TargetPlatform.iOS
            ? _iosClientId
            : null,
        serverClientId: _serverClientId.isNotEmpty
            ? _serverClientId
            : kIsWeb
            ? _webClientId
            : null,
      );
      await _initialization;
      if (kIsWeb) {
        _webEvents = _googleSignIn.authenticationEvents.listen(
          _handleWebEvent,
          onError: _handleSignInError,
        );
      }
      if (mounted) setState(() => _ready = true);
    } catch (_) {
      if (mounted) {
        setState(() => _error = 'Não foi possível iniciar o login com Google.');
      }
    }
  }

  Future<void> _handleWebEvent(GoogleSignInAuthenticationEvent event) async {
    if (event is GoogleSignInAuthenticationEventSignIn) {
      await _sendAccountToken(event.user);
    }
  }

  Future<void> _startNativeSignIn() async {
    if (!_ready || _busy || !widget.enabled) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final account = await _googleSignIn.authenticate();
      await _sendAccountToken(account, alreadyBusy: true);
    } on GoogleSignInException catch (error) {
      if (error.code != GoogleSignInExceptionCode.canceled && mounted) {
        setState(() => _error = 'O Google não concluiu a autenticação.');
      }
    } catch (_) {
      if (mounted) {
        setState(() => _error = 'Não foi possível entrar com Google.');
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _sendAccountToken(
    GoogleSignInAccount account, {
    bool alreadyBusy = false,
  }) async {
    if (mounted && !alreadyBusy) {
      setState(() {
        _busy = true;
        _error = null;
      });
    }
    try {
      final token = account.authentication.idToken;
      if (token == null || token.isEmpty) {
        throw StateError('Google não retornou um ID token.');
      }
      await widget.onIdToken(token);
    } catch (_) {
      if (mounted) {
        setState(() => _error = 'Não foi possível validar a conta Google.');
      }
    } finally {
      if (mounted && !alreadyBusy) setState(() => _busy = false);
    }
  }

  void _handleSignInError(Object error) {
    if (mounted) {
      setState(() => _error = 'O Google não concluiu a autenticação.');
    }
  }

  @override
  void dispose() {
    unawaited(_webEvents?.cancel());
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final unsupportedMessage = _isSupportedPlatform
        ? 'Configure o cliente OAuth do Google para ativar esta opção.'
        : 'No Windows, entre com e-mail e senha. O provedor Google está disponível no app móvel e na Web.';
    final enabled = widget.enabled && _ready && !_busy;
    final button = kIsWeb && _ready
        ? IgnorePointer(
            ignoring: !enabled,
            child: Opacity(
              opacity: enabled ? 1 : 0.55,
              child: web_button.renderGoogleButton(),
            ),
          )
        : OutlinedButton.icon(
            onPressed: enabled ? _startNativeSignIn : null,
            icon: const Text(
              'G',
              style: TextStyle(
                color: Color(0xFF4285F4),
                fontSize: 20,
                fontWeight: FontWeight.bold,
              ),
            ),
            label: Text(_busy ? 'Conectando...' : widget.label),
          );

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        button,
        if (!_ready || !_isSupportedPlatform) ...[
          const SizedBox(height: 4),
          Text(
            unsupportedMessage,
            style: const TextStyle(color: Color(0xFF757575), fontSize: 12),
          ),
        ],
        if (_error != null) ...[
          const SizedBox(height: 4),
          Text(
            _error!,
            style: TextStyle(
              color: Theme.of(context).colorScheme.error,
              fontSize: 12,
            ),
          ),
        ],
      ],
    );
  }
}
