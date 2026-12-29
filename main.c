#include  <stdio.h>
#include  <stdlib.h>
#include  <string.h>
#include <windows.h>

CRITICAL_SECTION criticalSection;
DWORD WINAPI CreatePopen(LPVOID lpParam)
{
    char *command = (char *)lpParam;
    FILE *fp;
    char buffer[1280];

    fp = _popen(command, "r");
    if (fp == NULL) {
        fprintf(stderr, "Failed to run command\n");
        return 1;
    }

    while (fgets(buffer, sizeof(buffer), fp) != NULL) {
        EnterCriticalSection(&criticalSection);
        printf("%s", buffer);
        LeaveCriticalSection(&criticalSection);
    }

    _pclose(fp);
    return 0;
}

int main(int argc , const char *argv[])

{

     InitializeCriticalSection(&criticalSection) ;
     HANDLE handle1 , handle2 ;
     DWORD handleId1 ,HandleId2 ;
     handle1 = CreateThread(NULL , 0 , CreatePopen , "cd env && cd script && activate && cd .. & cd.. && python bot-reservation/main.py" , 0 , &handleId1) ;
     handle2 = CreateThread(NULL , 0 , CreatePopen , "cd env && cd script && activate && cd .. & cd.. && python bot-reservation/main.py" , 0 , &HandleId2) ; 

     if(handle1 == NULL || handle2 == NULL)
     {
         fprintf(stderr , "Error creating threads\n") ;
         return 1 ;
     }

     WaitForSingleObject(handle1 , INFINITE) ;
     WaitForSingleObject(handle2 , INFINITE) ;




     close(handle1) ;
     close(handle2) ;
     DeleteCriticalSection(&criticalSection) ;
  

    

    return 1 ;
}