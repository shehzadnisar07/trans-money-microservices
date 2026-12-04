package com.transmoney.transactionservice.dto;

import lombok.Data;

@Data
public class AccountResponse {

    private String accountNumber;
    private String accountHolderName;
    private String email;
}
