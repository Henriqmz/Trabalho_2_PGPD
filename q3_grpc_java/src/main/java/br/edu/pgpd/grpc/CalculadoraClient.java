package br.edu.pgpd.grpc;

import br.edu.pgpd.grpc.generated.CalculadoraServiceGrpc;
import br.edu.pgpd.grpc.generated.IntervaloRequest;
import br.edu.pgpd.grpc.generated.PrimosResponse;
import br.edu.pgpd.grpc.generated.SomaResponse;
import io.grpc.ManagedChannel;
import io.grpc.ManagedChannelBuilder;

import java.util.concurrent.TimeUnit;

public class CalculadoraClient {

    public static void main(String[] args) throws InterruptedException {
        String host = "localhost";
        int porta = 50051;

        ManagedChannel channel = ManagedChannelBuilder
                .forAddress(host, porta)
                .usePlaintext()
                .build();

        try {
            CalculadoraServiceGrpc.CalculadoraServiceBlockingStub stub =
                    CalculadoraServiceGrpc.newBlockingStub(channel);

            IntervaloRequest reqQuadrados = IntervaloRequest.newBuilder()
                    .setInicio(1)
                    .setFim(100_000)
                    .build();

            SomaResponse respSoma = stub.somarQuadrados(reqQuadrados);
            System.out.printf("[Cliente gRPC] Soma dos quadrados [1..100.000] = %s (%.2f ms)%n",
                    respSoma.getSomaParcial(), respSoma.getTempoMs());

            IntervaloRequest reqPrimos = IntervaloRequest.newBuilder()
                    .setInicio(1)
                    .setFim(100_000)
                    .build();

            PrimosResponse respPrimos = stub.contarPrimos(reqPrimos);
            System.out.printf("[Cliente gRPC] Quantidade de primos [1..100.000] = %d (%.2f ms)%n",
                    respPrimos.getQuantidadePrimos(), respPrimos.getTempoMs());

        } finally {
            channel.shutdownNow().awaitTermination(5, TimeUnit.SECONDS);
        }
    }
}
