import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/core/app_state.dart';
import 'package:falapramim/src/core/ui_components.dart';
import 'package:falapramim/src/core/ui_helpers.dart';
import 'package:falapramim/src/models/business.dart';

class BusinessLogisticsScreen extends StatefulWidget {
  const BusinessLogisticsScreen({super.key});

  @override
  State<BusinessLogisticsScreen> createState() =>
      _BusinessLogisticsScreenState();
}

class _BusinessLogisticsScreenState extends State<BusinessLogisticsScreen> {
  final _latitude = TextEditingController();
  final _longitude = TextEditingController();
  final _baseFee = TextEditingController();
  final _perKmFee = TextEditingController();
  final _roadFactor = TextEditingController();
  final _averageSpeed = TextEditingController();
  String? _loadedBusinessId;
  bool _saving = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final business = context.read<AppState>().activeBusiness;
    if (business != null && business.id != _loadedBusinessId) {
      _loadBusiness(business);
    }
  }

  void _loadBusiness(Business business) {
    _loadedBusinessId = business.id;
    _latitude.text = business.latitude?.toString() ?? '';
    _longitude.text = business.longitude?.toString() ?? '';
    _baseFee.text = _money(business.deliveryBaseCents);
    _perKmFee.text = _money(business.deliveryPerKmCents);
    _roadFactor.text = business.deliveryRoadFactor.toString();
    _averageSpeed.text = business.deliveryAverageSpeedKmh.toString();
  }

  @override
  void dispose() {
    _latitude.dispose();
    _longitude.dispose();
    _baseFee.dispose();
    _perKmFee.dispose();
    _roadFactor.dispose();
    _averageSpeed.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final business = context.watch<AppState>().activeBusiness;
    if (business == null) {
      return const Center(
        child: Padding(
          padding: EdgeInsets.all(24),
          child: Text('Selecione um negócio para configurar as entregas.'),
        ),
      );
    }
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Text(
          'Local de saída e preços',
          style: Theme.of(context).textTheme.titleLarge,
        ),
        const SizedBox(height: 8),
        const Text(
          'Informe as coordenadas do estabelecimento e os valores usados na estimativa. '
          'O endereço de destino vem do pedido; a localização do cliente só é enviada quando ele solicita uma cotação.',
        ),
        const SizedBox(height: 16),
        Row(
          children: [
            Expanded(
              child: AppTextField(
                controller: _latitude,
                label: 'Latitude',
                hint: '-23,5505',
                keyboardType: const TextInputType.numberWithOptions(
                  decimal: true,
                  signed: true,
                ),
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: AppTextField(
                controller: _longitude,
                label: 'Longitude',
                hint: '-46,6333',
                keyboardType: const TextInputType.numberWithOptions(
                  decimal: true,
                  signed: true,
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 12),
        AppTextField(
          controller: _baseFee,
          label: 'Taxa base (R\$)',
          keyboardType: const TextInputType.numberWithOptions(decimal: true),
        ),
        const SizedBox(height: 12),
        AppTextField(
          controller: _perKmFee,
          label: 'Valor por quilômetro (R\$)',
          keyboardType: const TextInputType.numberWithOptions(decimal: true),
        ),
        const SizedBox(height: 12),
        AppTextField(
          controller: _roadFactor,
          label: 'Fator de trajeto estimado (1 a 3)',
          keyboardType: const TextInputType.numberWithOptions(decimal: true),
        ),
        const SizedBox(height: 12),
        AppTextField(
          controller: _averageSpeed,
          label: 'Velocidade média estimada (km/h)',
          keyboardType: const TextInputType.numberWithOptions(decimal: true),
        ),
        const SizedBox(height: 16),
        PrimaryButton(
          onPressed: _saving ? null : () => _save(context, business),
          icon: Icons.save_outlined,
          label: _saving ? 'Salvando…' : 'Salvar configuração',
        ),
        const SizedBox(height: 8),
        Text(
          'Sem um serviço de rotas configurado, o app usa distância geográfica multiplicada pelo fator de trajeto; o prazo é uma estimativa, não uma garantia.',
          style: Theme.of(context).textTheme.bodySmall,
        ),
      ],
    );
  }

  Future<void> _save(BuildContext context, Business business) async {
    final latitudeText = _latitude.text.trim();
    final longitudeText = _longitude.text.trim();
    if (latitudeText.isEmpty != longitudeText.isEmpty) {
      showMessage(
        context,
        'Informe latitude e longitude juntas, ou deixe ambas vazias.',
      );
      return;
    }
    final latitude = latitudeText.isEmpty ? null : _decimal(latitudeText);
    final longitude = longitudeText.isEmpty ? null : _decimal(longitudeText);
    final baseFee = _decimal(_baseFee.text);
    final perKmFee = _decimal(_perKmFee.text);
    final roadFactor = _decimal(_roadFactor.text);
    final averageSpeed = _decimal(_averageSpeed.text);
    if ((latitudeText.isNotEmpty &&
            (latitude == null || latitude < -90 || latitude > 90)) ||
        (longitudeText.isNotEmpty &&
            (longitude == null || longitude < -180 || longitude > 180)) ||
        baseFee == null ||
        baseFee < 0 ||
        perKmFee == null ||
        perKmFee < 0 ||
        roadFactor == null ||
        roadFactor < 1 ||
        roadFactor > 3 ||
        averageSpeed == null ||
        averageSpeed < 5 ||
        averageSpeed > 100) {
      showMessage(
        context,
        'Revise coordenadas, taxas e estimativas informadas.',
      );
      return;
    }

    final appState = context.read<AppState>();
    final messenger = ScaffoldMessenger.of(context);
    void showFeedback(String message) {
      if (messenger.mounted) {
        messenger.showSnackBar(SnackBar(content: Text(message)));
      }
    }

    setState(() => _saving = true);
    try {
      await appState.businessRepository.updateLogistics(
        businessId: business.id,
        latitude: latitude,
        longitude: longitude,
        deliveryBaseCents: (baseFee * 100).round(),
        deliveryPerKmCents: (perKmFee * 100).round(),
        deliveryRoadFactor: roadFactor,
        deliveryAverageSpeedKmh: averageSpeed,
      );
      if (!mounted) return;
      await appState.refreshBusinesses();
      if (!mounted) return;
      showFeedback('Configuração de entrega salva.');
    } on ApiException catch (error) {
      if (mounted) {
        showFeedback(error.message);
      }
    } catch (_) {
      if (mounted) {
        showFeedback('Não foi possível salvar a configuração.');
      }
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  double? _decimal(String value) =>
      double.tryParse(value.trim().replaceAll(',', '.'));

  String _money(int cents) =>
      (cents / 100).toStringAsFixed(2).replaceAll('.', ',');
}
