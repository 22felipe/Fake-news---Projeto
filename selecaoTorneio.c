#include <stdio.h>
#include <stdlib.h>
#include <time.h>
//mudar selecao, duas opções elitista , torneio, e roleta, guarda a impressão que foi
//  gerada e o numero de gerações.
// Função heurística


#define TAM_POP 10
#define TAM_cromo 20
#define MAX_GERACOES 30

int avaliar_cr (int cromossomo[]){
    int q = 0;
    for ( int i =0 ; i < TAM_cromo - 1; i++){
        if( cromossomo [i] ==0 && cromossomo [i + 1] ==1){
            q++;
        }
    }
    return q;
}

void inicializar (int pop [][TAM_cromo]){
    for (int i = 0; i < TAM_POP; i++){
        for (int j =0; j< TAM_cromo; j++){
            pop [i][j] = rand () %2;

        }
    }
}

void avaliar_pop (int pop [][TAM_cromo], int aptidao[]){
    for (int i = 0; i < TAM_POP; i++){
        aptidao [i] = avaliar_cr(pop[i]);
    }

}

void cruzamento (int pai1[], int pai2[], int desci1[], int desci2[]){
    int corte = 1 + rand () % (TAM_cromo - 1);
    
    for( int i = 0; i < corte; i++){
        desci1[i] = pai1[i];
        desci2[i] = pai2[i];
    }
    for (int i = corte; i< TAM_cromo; i++){
        desci1[i]= pai2[i];
        desci2[i]= pai1[i];
    }
}

void mutacao (int cromossomo[]){
    for(int i = 0; i < TAM_cromo; i++){
        if(rand () % 100  < 10){
            cromossomo[i] = 1 - cromossomo [i];
        }
    }
}

void ordenar (int pop [][TAM_cromo], int aptidao[], int tamanho, int geracao[]){
    for (int i =0; i< tamanho - 1; i++){
        for (int j = i + 1; j < tamanho; j ++){
            if(aptidao [ i] <aptidao [j]){
                int apt = aptidao [i];
                aptidao[i] =  aptidao[j];
                aptidao[j] = apt;

                 int ger = geracao[i];
                geracao[i] = geracao[j];
                geracao[j] = ger;

                for (int k = 0; k < TAM_cromo; k++){
                    int gene = pop [i][k];
                    pop[i][k] = pop [j][k];
                    pop[j][k] = gene;
                }
            }
        }
    }
}

void imprimir(int pop[][TAM_cromo], int aptidao[], int geracao[]){
    printf("populacao atual: \n");

    for (int i = 0; i<TAM_POP; i++){
        printf("cromossomo %d: ", i + 1);
        for(int j = 0; j<TAM_cromo; j++){
            printf("%d", pop[i][j]);
        }
        printf(" - aptidao: %d - geracao: %d\n", aptidao[i], geracao[i]);;
    }
}

int selecao_torneio (int apitidao[]){
    int melhor =  rand() %TAM_POP; //escolhendo um numero aleátorio que vai de o a tam-1

    for (int i= 1; i < 3; i++){
        int candidato= rand() %TAM_POP;

        if(apitidao[candidato] > apitidao[melhor]){
            melhor= candidato;
        }
    }

    return melhor;
}

void iniciarGeracao(int geracao[TAM_POP]){

    for (int i = 0; i < TAM_POP; i++) {
    geracao[i] = 0;
}
}

int main (){

    srand(time(NULL));
    int pop[TAM_POP][TAM_cromo];
    int aptidao[TAM_POP];
    int geracao[TAM_POP];
    int t = 0;

    //preenche a pop com cromossomos aléatorios (0  ou 1)
    inicializar(pop);
    /*
        Avalia a aptidão de cada cromossomo. 
        Cada ocorrência de 01 em posições consecutivas soma +1 à aptidão.
    */
    avaliar_pop(pop, aptidao); 

    iniciarGeracao(geracao);


    
    while(t < MAX_GERACOES){
        t++;
        int descendente[TAM_POP][TAM_cromo];
        int aptidao_descendente[TAM_POP];
        int descendente_q = 0;
        int geracao_descendente[TAM_POP];

        // Realiza 5 cruzamentos, 
        //escolhendo dois pais por torneio em cada cruzamento e gerando 2 descendentes por vez.
        for(int p = 0; p < TAM_POP - 1; p += 2){

            int pai1_idx = selecao_torneio(aptidao);
            int pai2_idx = selecao_torneio(aptidao);

            // o descendente 1 recebe x genes do pai 1 e y genes do pai 2, 
            //o mesmo ocorre com o descendete 2
            cruzamento(
                pop[pai1_idx],
                pop[pai2_idx],
                descendente[descendente_q],
                descendente[descendente_q + 1]
            );

            //inidica a geração do descendete
            geracao_descendente[descendente_q] = t;
            geracao_descendente[descendente_q + 1] = t;


            //Percorre todos os genes do descendente e, com 10% de chance para cada gene, troca 0 por 1 ou 1 por 0.
            mutacao(descendente[descendente_q]);
            mutacao(descendente[descendente_q + 1]);

            //calcula a apitidao dos descendentes gerados
            aptidao_descendente[descendente_q] =
                avaliar_cr(descendente[descendente_q]);

            aptidao_descendente[descendente_q + 1] =
                avaliar_cr(descendente[descendente_q + 1]);

            //são gerados 2 descendetes por cruzamento
            descendente_q += 2;
        }

        //cria um vetor temporario para guardar os descentes e a população original
        int sequenciamento[TAM_POP * 2][TAM_cromo];
        int seq_aptidao[TAM_POP * 2];
        int seq_geracao[TAM_POP * 2];

        //copia a populacao atual e sua apitidao para o vector temporario
        for (int i = 0; i < TAM_POP; i++){
            for(int j = 0; j < TAM_cromo; j++){
                sequenciamento[i][j] = pop [i][j];
            }
            seq_aptidao[i]= aptidao[i];
            seq_geracao[i] = geracao[i];
        }

        //copia os descendentes e sua apitidao para o vector temporario
        for (int i =0; i < descendente_q; i++){
            for(int j = 0; j < TAM_cromo; j++){
                sequenciamento[TAM_POP + i][j] = descendente[i][j];
            }
            seq_aptidao[TAM_POP + i] = aptidao_descendente[i];
            seq_geracao[TAM_POP + i] = geracao_descendente[i];
        }

        //Ordena a população temporária da maior para a menor aptidão utilizando Bubble Sort.
        ordenar(sequenciamento, seq_aptidao, TAM_POP + descendente_q, seq_geracao);

        //Copia os 10 indivíduos de maior aptidão do vetor temporário para a população, formando a nova geração.
        for(int i = 0; i < TAM_POP; i++){
            for (int j = 0; j<TAM_cromo; j++){
                pop[i][j] = sequenciamento[i][j];
            }
            aptidao[i] = seq_aptidao[i];
            geracao[i] = seq_geracao[i];
        } 
    }

    imprimir(pop, aptidao, geracao);
    
    return 0;
}