package br.edu.pgpd.grpc;

import br.edu.pgpd.grpc.generated.CalculadoraServiceGrpc;
import br.edu.pgpd.grpc.generated.IntervaloRequest;
import br.edu.pgpd.grpc.generated.PrimosResponse;
import br.edu.pgpd.grpc.generated.SomaResponse;
import io.grpc.Server;
import io.grpc.ServerBuilder;
import io.grpc.stub.StreamObserver;

import java.io.IOException;
import java.math.BigInteger;

public class CalculadoraServer {

    private static final int PORTA = 50051;

    public static void main(String[] args) throws IOException, InterruptedException {
        Server server = ServerBuilder.forPort(PORTA)
                .addService(new CalculadoraServiceImpl())
                .build()
                .start();

        System.out.println("[Servidor gRPC] Iniciado e escutando na porta " + PORTA);

        Runtime.getRuntime().addShutdownHook(new Thread(() -> {
            System.out.println("[Servidor gRPC] Encerrando servidor...");
            server.shutdown();
        }));

        server.awaitTermination();
    }

    static class CalculadoraServiceImpl extends CalculadoraServiceGrpc.CalculadoraServiceImplBase {

        @Override
        public void somarQuadrados(IntervaloRequest request,
                                   StreamObserver<SomaResponse> responseObserver) {
            long t0 = System.nanoTime();
            long inicio = request.getInicio();
            long fim = request.getFim();

            BigInteger soma = BigInteger.ZERO;
            for (long i = inicio; i <= fim; i++) {
                BigInteger bi = BigInteger.valueOf(i);
                soma = soma.add(bi.multiply(bi));
            }

            double tempoMs = (System.nanoTime() - t0) / 1_000_000.0;

            SomaResponse resposta = SomaResponse.newBuilder()
                    .setSomaParcial(soma.toString())
                    .setTempoMs(tempoMs)
                    .build();

            responseObserver.onNext(resposta);
            responseObserver.onCompleted();
        }

        @Override
        public void contarPrimos(IntervaloRequest request,
                                 StreamObserver<PrimosResponse> responseObserver) {
            long t0 = System.nanoTime();
            long inicio = request.getInicio();
            long fim = request.getFim();

            long contagem = 0;
            for (long n = inicio; n <= fim; n++) {
                if (ehPrimo(n)) {
                    contagem++;
                }
            }

            double tempoMs = (System.nanoTime() - t0) / 1_000_000.0;

            PrimosResponse resposta = PrimosResponse.newBuilder()
                    .setQuantidadePrimos(contagem)
                    .setTempoMs(tempoMs)
                    .build();

            responseObserver.onNext(resposta);
            responseObserver.onCompleted();
        }

        private boolean ehPrimo(long n) {
            if (n < 2) return false;
            if (n < 4) return true;
            if (n % 2 == 0 || n % 3 == 0) return false;
            long limite = (long) Math.sqrt(n);
            for (long i = 5; i <= limite; i += 6) {
                if (n % i == 0 || n % (i + 2) == 0) return false;
            }
            return true;
        }
    }
}
